# PDF Scraper

A Python-based scraper that finds, downloads, and extracts text from PDF files on websites.

## Features

- Scrapes websites for PDF file links
- Downloads PDF files automatically
- Extracts text from downloaded PDFs for search and analysis
- Search within downloaded PDFs for specific terms
- Avoids duplicate downloads
- Respects rate limiting with delays between requests
- Can stay on same domain or follow external links
- Saves scraping results in JSON format
- Organized download directory
- File size tracking and reporting

## Installation

1. Clone or download this repository
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the scraper directly:

```bash
python3 pdf_scraper.py
```

The scraper will:
1. Ask for a website URL to scrape
2. Crawl the site looking for PDF links
3. Download any PDF files found
4. Save results to a JSON file
5. Store PDFs in a `pdfs/` directory

## Output

The scraper creates:
- `pdfs/` directory - Contains all downloaded PDF files
- `pdf_scrape_results_YYYYMMDD_HHMMSS.json` - JSON file with scraping results including:
  - PDF URLs
  - Filenames
  - File sizes
  - Source pages
  - Download timestamps

## Requirements

- Python 3.x
- requests
- beautifulsoup4
- PyPDF2 (for text extraction and search functionality)

## How It Works

1. **URL Discovery**: Finds all links on a page and checks if they point to PDF files
2. **PDF Verification**: Checks both file extension and content-type to confirm PDFs
3. **Smart Filename Generation**: Creates meaningful filenames from page titles or URL hashes
4. **Duplicate Prevention**: Skips downloading files that already exist
6. **Text Extraction**: Extracts text content from downloaded PDFs using PyPDF2
7. **Search Functionality**: Allows searching within extracted PDF text for specific terms
8. **Recursive Crawling**: Optionally follows links to find more PDFs (same domain only by default)
9. **Rate Limiting**: Includes delays between requests to be respectful to target servers

## Example Use Cases

- **Academic Research**: Download papers from university repositories and search for specific topics or keywords
- **Government Documents**: Collect PDF reports from agency websites and extract relevant information
- **Business Intelligence**: Gather whitepapers, case studies, or financial reports and search for specific data points
- **Documentation**: Download manuals, guides, or technical specifications and search for troubleshooting information
- **Legal Research**: Collect court documents, regulations, or legal filings and search for specific cases or precedents
- **Content Analysis**: Analyze large collections of PDFs for research, trend analysis, or information gathering

## Text Extraction and Search Capabilities

The PDF scraper now includes built-in text extraction and search functionality:

- **Text Extraction**: Uses PyPDF2 to extract text content from downloaded PDFs
- **Search Functionality**: Search for specific terms within extracted PDF text with options for case-sensitive or case-insensitive search
- **Context Display**: Shows matching text with surrounding context for better understanding
- **Batch Search**: Search across all downloaded PDFs at once

## Notes

- The scraper includes a 1-second delay between requests to be respectful to websites
- User-Agent is set to mimic a regular browser
- Only downloads files that are verified as PDFs (by extension and/or content-type)
- Respects robots.txt implicitly through reasonable request rates
- For large websites, consider limiting the number of pages to scrape
- Text extraction requires PyPDF2 (included in requirements.txt)
- Search works best with text-based PDFs (not scanned images)

## Disclaimer

This scraper is for educational and legitimate use only. Please check each website's Terms of Service and robots.txt before scraping, and always respect rate limits, copyright laws, and intellectual property rights. Only download PDFs that you have permission to access and use.