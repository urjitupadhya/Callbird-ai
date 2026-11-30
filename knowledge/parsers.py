"""Document parsers for RAG knowledge ingestion.

Supports PDF, DOCX, Markdown, CSV, and plain text files.
"""

from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ParsedDocument:
    """Structured representation of a parsed document."""
    
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    sections: List[Dict[str, str]] = field(default_factory=list)


class DocumentParser(ABC):
    """Abstract base class for document parsers."""
    
    @abstractmethod
    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse a document file and return structured content."""
        pass
    
    @abstractmethod
    def supports(self, file_path: Path) -> bool:
        """Check if this parser supports the given file type."""
        pass


class PDFParser(DocumentParser):
    """Parser for PDF documents using PyPDF2."""
    
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.pdf'
    
    def parse(self, file_path: Path) -> ParsedDocument:
        """Extract text from PDF file."""
        try:
            import PyPDF2
        except ImportError:
            raise ImportError("PyPDF2 is required for PDF parsing. Install with: pip install PyPDF2")
        
        text_parts = []
        sections = []
        metadata = {"file_type": "pdf", "file_name": file_path.name}
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata["page_count"] = len(pdf_reader.pages)
                
                # Extract PDF metadata if available
                if pdf_reader.metadata:
                    if pdf_reader.metadata.title:
                        metadata["title"] = pdf_reader.metadata.title
                    if pdf_reader.metadata.author:
                        metadata["author"] = pdf_reader.metadata.author
                
                # Extract text from each page
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    if page_text.strip():
                        text_parts.append(page_text)
                        sections.append({
                            "page": str(page_num + 1),
                            "content": page_text
                        })
        
        except Exception as e:
            raise ValueError(f"Failed to parse PDF file {file_path}: {e}")
        
        full_text = "\n\n".join(text_parts)
        return ParsedDocument(text=full_text, metadata=metadata, sections=sections)


class DOCXParser(DocumentParser):
    """Parser for Microsoft Word documents using python-docx."""
    
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in ['.docx', '.doc']
    
    def parse(self, file_path: Path) -> ParsedDocument:
        """Extract text from DOCX file."""
        try:
            import docx
        except ImportError:
            raise ImportError("python-docx is required for DOCX parsing. Install with: pip install python-docx")
        
        text_parts = []
        sections = []
        metadata = {"file_type": "docx", "file_name": file_path.name}
        
        try:
            doc = docx.Document(file_path)
            
            # Extract core properties if available
            if doc.core_properties.title:
                metadata["title"] = doc.core_properties.title
            if doc.core_properties.author:
                metadata["author"] = doc.core_properties.author
            
            metadata["paragraph_count"] = len(doc.paragraphs)
            
            # Extract text from paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells)
                    if row_text.strip():
                        text_parts.append(row_text)
        
        except Exception as e:
            raise ValueError(f"Failed to parse DOCX file {file_path}: {e}")
        
        full_text = "\n".join(text_parts)
        return ParsedDocument(text=full_text, metadata=metadata, sections=sections)


class MarkdownParser(DocumentParser):
    """Parser for Markdown documents using mistune."""
    
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in ['.md', '.markdown']
    
    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse Markdown file, extracting text and structure."""
        try:
            import mistune
        except ImportError:
            raise ImportError("mistune is required for Markdown parsing. Install with: pip install mistune")
        
        metadata = {"file_type": "markdown", "file_name": file_path.name}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                markdown_text = file.read()
            
            # Parse markdown to extract plain text
            # mistune v3 has a different API
            try:
                # Try mistune v3 API
                md = mistune.create_markdown(renderer='html')
                html = md(markdown_text)
                
                # Simple HTML to text conversion (strip tags)
                import re
                text = re.sub(r'<[^>]+>', '', html)
                text = re.sub(r'\n\s*\n', '\n\n', text)
            except (AttributeError, TypeError):
                # Fallback: use raw markdown text
                text = markdown_text
            
            # Extract sections based on headers
            sections = []
            current_section = {"title": "Introduction", "content": ""}
            
            for line in markdown_text.split('\n'):
                if line.startswith('#'):
                    # Save previous section if it has content
                    if current_section["content"].strip():
                        sections.append(current_section)
                    
                    # Start new section
                    title = line.lstrip('#').strip()
                    current_section = {"title": title, "content": ""}
                else:
                    current_section["content"] += line + "\n"
            
            # Add last section
            if current_section["content"].strip():
                sections.append(current_section)
            
            metadata["section_count"] = len(sections)
        
        except Exception as e:
            raise ValueError(f"Failed to parse Markdown file {file_path}: {e}")
        
        return ParsedDocument(text=text, metadata=metadata, sections=sections)


class CSVParser(DocumentParser):
    """Parser for CSV files using pandas."""
    
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() == '.csv'
    
    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse CSV file into structured text."""
        try:
            import pandas as pd
        except ImportError:
            raise ImportError("pandas is required for CSV parsing. Install with: pip install pandas")
        
        metadata = {"file_type": "csv", "file_name": file_path.name}
        sections = []
        
        try:
            # Read CSV file
            df = pd.read_csv(file_path)
            
            metadata["row_count"] = len(df)
            metadata["column_count"] = len(df.columns)
            metadata["columns"] = df.columns.tolist()
            
            # Convert to structured text
            text_parts = []
            
            # Add header
            text_parts.append("Columns: " + ", ".join(df.columns))
            text_parts.append("")
            
            # Add rows as structured text
            for idx, row in df.iterrows():
                row_text = " | ".join(f"{col}: {row[col]}" for col in df.columns)
                text_parts.append(row_text)
                
                # Create sections for batches of rows
                if len(sections) == 0 or len(sections[-1].get("rows", [])) >= 50:
                    sections.append({
                        "batch": str(len(sections) + 1),
                        "rows": [row_text]
                    })
                else:
                    sections[-1]["rows"].append(row_text)
        
        except Exception as e:
            raise ValueError(f"Failed to parse CSV file {file_path}: {e}")
        
        full_text = "\n".join(text_parts)
        return ParsedDocument(text=full_text, metadata=metadata, sections=sections)


class TextParser(DocumentParser):
    """Parser for plain text files."""
    
    def supports(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in ['.txt', '.text']
    
    def parse(self, file_path: Path) -> ParsedDocument:
        """Read plain text file."""
        metadata = {"file_type": "text", "file_name": file_path.name}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            
            metadata["char_count"] = len(text)
            metadata["line_count"] = text.count('\n') + 1
        
        except Exception as e:
            raise ValueError(f"Failed to parse text file {file_path}: {e}")
        
        return ParsedDocument(text=text, metadata=metadata, sections=[])


def get_parser(file_path: Path) -> DocumentParser:
    """Factory function to get appropriate parser for a file.
    
    Args:
        file_path: Path to the document file
        
    Returns:
        DocumentParser instance for the file type
        
    Raises:
        ValueError: If file type is not supported
    """
    file_path = Path(file_path)
    
    parsers = [
        PDFParser(),
        DOCXParser(),
        MarkdownParser(),
        CSVParser(),
        TextParser(),
    ]
    
    for parser in parsers:
        if parser.supports(file_path):
            return parser
    
    raise ValueError(
        f"Unsupported file type: {file_path.suffix}. "
        f"Supported types: .pdf, .docx, .md, .csv, .txt"
    )
