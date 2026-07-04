#!/usr/bin/env python3
"""
PDF Scraper
Scrapes and downloads PDF files from websites
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import logging
import os
from urllib.parse import urljoin, urlparse
import hashlib

# PDF text extraction
try:
    import PyPDF2
    HAS_PDF_LIBRARY = True
except ImportError:
    HAS_PDF_LIBRARY = False
    logging.warning("PyPDF2 not installed. PDF text extraction will not be available.")

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PDFScraper:
    def __init__(self, download_dir="pdfs"):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.download_dir = download_dir
        self.scraped_pdfs = []
        
        # Create download directory if it doesn't exist
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)
            logger.info(f"Created download directory: {self.download_dir}")
    
    def is_pdf_url(self, url):
        """Check if a URL points to a PDF file"""
        if not url:
            return False
        
        # Check by extension
        if url.lower().endswith('.pdf'):
            return True
        
        # Check by content-type header (requires making a HEAD request)
        try:
            response = self.session.head(url, timeout=5)
            content_type = response.headers.get('content-type', '').lower()
            return 'application/pdf' in content_type
        except:
            # If HEAD fails, fall back to extension check
            return url.lower().endswith('.pdf')
    
    def get_pdf_filename(self, url, page_title=""):
        """Generate a filename for the PDF"""
        # Extract filename from URL
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        
        # If no filename in URL, generate one
        if not filename or not filename.endswith('.pdf'):
            # Create filename from page title or URL hash
            if page_title:
                # Clean page title for use as filename
                clean_title = "".join(c for c in page_title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                clean_title = clean_title.replace(' ', '_')[:50]  # Limit length
                url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
                filename = f"{clean_title}_{url_hash}.pdf"
            else:
                url_hash = hashlib.md5(url.encode()).hexdigest()
                filename = f"document_{url_hash}.pdf"
        
        # Ensure it ends with .pdf
        if not filename.lower().endswith('.pdf'):
            filename += '.pdf'
            
        return filename
    
    def download_pdf(self, url, page_url="", page_title=""):
        """Download a PDF file from URL"""
        try:
            logger.info(f"Downloading PDF: {url}")
            
            # Get the PDF content
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Verify it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'application/pdf' not in content_type and not url.lower().endswith('.pdf'):
                # Check if content starts with PDF signature
                if not response.content.startswith(b'%PDF'):
                    logger.warning(f"URL does not appear to be a valid PDF: {url}")
                    return False
            
            # Generate filename
            filename = self.get_pdf_filename(url, page_title)
            filepath = os.path.join(self.download_dir, filename)
            
            # Avoid downloading duplicates
            if os.path.exists(filepath):
                logger.info(f"PDF already exists, skipping: {filename}")
                return True
            
            # Save the PDF
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            # Record the downloaded PDF
            pdf_record = {
                'url': url,
                'filename': filename,
                'filepath': filepath,
                'page_url': page_url,
                'page_title': page_title,
                'file_size': len(response.content),
                'downloaded_at': datetime.now().isoformat()
            }
            
            self.scraped_pdfs.append(pdf_record)
            logger.info(f"Successfully downloaded: {filename} ({len(response.content)} bytes)")
            return True
            
        except Exception as e:
            logger.error(f"Error downloading PDF from {url}: {e}")
            return False
    
    def scrape_page_for_pdfs(self, url):
        """Scrape a single page for PDF links"""
        logger.info(f"Scraping page for PDFs: {url}")
        pdf_links = []
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            page_title = soup.title.string.strip() if soup.title else "Untitled Page"
            
            # Find all links
            links = soup.find_all('a', href=True)
            
            for link in links:
                href = link.get('href')
                if not href:
                    continue
                
                # Convert relative URLs to absolute
                pdf_url = urljoin(url, href)
                
                # Check if it's a PDF
                if self.is_pdf_url(pdf_url):
                    link_text = link.get_text(strip=True)
                    pdf_links.append({
                        'url': pdf_url,
                        'text': link_text,
                        'page_url': url,
                        'page_title': page_title
                    })
            
            logger.info(f"Found {len(pdf_links)} PDF links on {url}")
            return pdf_links, page_title
            
        except Exception as e:
            logger.error(f"Error scraping page {url}: {e}")
            return [], ""
    
    def scrape_website(self, start_url, max_pages=10, same_domain_only=True):
        """Scrape a website for PDF files"""
        logger.info(f"Starting PDF scrape from: {start_url}")
        
        # Reset tracking
        self.scraped_pdfs = []
        visited_urls = set()
        urls_to_visit = [start_url]
        
        # Get base domain for same-domain checking
        base_domain = urlparse(start_url).netloc
        
        pages_scraped = 0
        
        while urls_to_visit and pages_scraped < max_pages:
            current_url = urls_to_visit.pop(0)
            
            if current_url in visited_urls:
                continue
                
            visited_urls.add(current_url)
            pages_scraped += 1
            
            logger.info(f"Scraping page {pages_scraped}/{max_pages}: {current_url}")
            
            # Scrape current page for PDFs
            pdf_links, page_title = self.scrape_page_for_pdfs(current_url)
            
            # Download found PDFs
            for pdf_info in pdf_links:
                self.download_pdf(
                    pdf_info['url'], 
                    pdf_info['page_url'], 
                    pdf_info['page_title']
                )
            
            # Find more pages to crawl (if same_domain_only is True)
            if same_domain_only and pages_scraped < max_pages:
                try:
                    response = self.session.get(current_url, timeout=10)
                    soup = BeautifulSoup(response.content, 'html.parser')
                    links = soup.find_all('a', href=True)
                    
                    for link in links:
                        href = link.get('href')
                        if not href:
                            continue
                        
                        absolute_url = urljoin(current_url, href)
                        parsed_url = urlparse(absolute_url)
                        
                        # Only follow links on the same domain
                        if (parsed_url.netloc == base_domain and 
                            absolute_url not in visited_urls and 
                            absolute_url not in urls_to_visit):
                            # Avoid common non-content URLs
                            skip_patterns = ['#', 'javascript:', 'mailto:', '.css', '.js', '.jpg', '.png', '.gif']
                            if not any(pattern in absolute_url.lower() for pattern in skip_patterns):
                                urls_to_visit.append(absolute_url)
                                
                except Exception as e:
                    logger.warning(f"Error finding links on {current_url}: {e}")
            
            # Be respectful - delay between requests
            time.sleep(1)
        
        logger.info(f"Scraping completed. Visited {pages_scraped} pages, found {len(self.scraped_pdfs)} PDFs")
        return self.scraped_pdfs
    
    def save_results(self, filename=None):
        """Save scraping results to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"pdf_scrape_results_{timestamp}.json"
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.scraped_pdfs, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved scrape results to {filename}")
            return filename
        except Exception as e:
            logger.error(f"Error saving results: {e}")
            return None
    
    def get_summary(self):
        """Get a summary of the scraping results"""
        total_size = sum(pdf['file_size'] for pdf in self.scraped_pdfs)
        return {
            'total_pdfs': len(self.scraped_pdfs),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'download_directory': self.download_dir,
            'files': [{'filename': pdf['filename'], 'size_kb': round(pdf['file_size'] / 1024, 1)} 
                     for pdf in self.scraped_pdfs]
        }

    def extract_text_from_pdf(self, pdf_path):
        """Extract text content from a PDF file"""
        if not HAS_PDF_LIBRARY:
            logger.error("PDF text extraction not available. PyPDF2 is not installed.")
            return None
            
        try:
            text_content = ""
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text_content += page.extract_text() + "\n"
            return text_content.strip()
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
            return None

    def search_in_pdf(self, pdf_path, search_term, case_sensitive=False):
        """Search for a term within a PDF file"""
        if not HAS_PDF_LIBRARY:
            logger.error("PDF text extraction not available. PyPDF2 is not installed.")
            return []
            
        try:
            text = self.extract_text_from_pdf(pdf_path)
            if text is None:
                return []
                
            if not case_sensitive:
                text = text.lower()
                search_term = search_term.lower()
                
            # Find all occurrences and their positions
            matches = []
            start = 0
            while True:
                pos = text.find(search_term, start)
                if pos == -1:
                    break
                # Get context around the match (50 chars before and after)
                context_start = max(0, pos - 50)
                context_end = min(len(text), pos + len(search_term) + 50)
                context = text[context_start:context_end]
                matches.append({
                    'position': pos,
                    'context': context,
                    'match': text[pos:pos+len(search_term)]
                })
                start = pos + 1
                
            return matches
        except Exception as e:
            logger.error(f"Error searching in PDF {pdf_path}: {e}")
            return []

    def search_all_pdfs(self, search_term, case_sensitive=False):
        """Search for a term across all downloaded PDFs"""
        if not HAS_PDF_LIBRARY:
            logger.error("PDF text extraction not available. PyPDF2 is not installed.")
            return {}
            
        results = {}
        for pdf_record in self.scraped_pdfs:
            filepath = pdf_record['filepath']
            if os.path.exists(filepath):
                matches = self.search_in_pdf(filepath, search_term, case_sensitive)
                if matches:
                    results[pdf_record['filename']] = {
                        'filepath': filepath,
                        'matches': matches,
                        'match_count': len(matches)
                    }
        return results

def main():
    """Main function to run the PDF scraper"""
    print("=== PDF Scraper ===")
    print("This tool will scrape a website for PDF files and download them.")
    print()
    
    # Get URL from user
    start_url = input("Enter the website URL to scrape for PDFs: ").strip()
    
    if not start_url:
        print("No URL provided. Using example URL: https://www.gov.uk/government/collections")
        start_url = "https://www.gov.uk/government/collections"
    
    # Ensure URL has protocol
    if not start_url.startswith(('http://', 'https://')):
        start_url = 'https://' + start_url
    
    # Optional: Ask for parameters
    try:
        max_pages_input = input("Maximum pages to scrape (default 10): ").strip()
        max_pages = int(max_pages_input) if max_pages_input else 10
    except ValueError:
        max_pages = 10
    
    same_domain = input("Stay on same domain only? (Y/n): ").strip().lower()
    same_domain_only = same_domain != 'n'
    
    print(f"\nStarting scrape of: {start_url}")
    print(f"Max pages: {max_pages}")
    print(f"Same domain only: {same_domain_only}")
    print("-" * 50)
    
    # Create scraper and run
    scraper = PDFScraper()
    pdfs = scraper.scrape_website(start_url, max_pages=max_pages, same_domain_only=same_domain_only)
    
    # Save results
    results_file = scraper.save_results()
    
    # Show summary
    summary = scraper.get_summary()
    print("\n" + "="*50)
    print("SCRAPING COMPLETE")
    print("="*50)
    print(f"PDFs found and downloaded: {summary['total_pdfs']}")
    print(f"Total size: {summary['total_size_mb']} MB")
    print(f"Download directory: {scraper.download_dir}")
    print(f"Results saved to: {results_file}")
    
    if summary['total_pdfs'] > 0:
        print("\nDownloaded files:")
        for file_info in summary['files']:
            print(f"  • {file_info['filename']} ({file_info['size_kb']} KB)")
    else:
        print("\nNo PDF files were found on the specified website.")
        print("Try:")
        print("  - A different website")
        print("  - Checking if the site requires login")
        print("  - Looking for PDF links manually to verify they exist")

if __name__ == "__main__":
    main()