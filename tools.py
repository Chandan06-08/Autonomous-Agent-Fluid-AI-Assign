import os
from docx import Document
from docx.shared import Pt
import json
import uuid

def generate_word_document(document_data: dict, output_dir: str = "output") -> str:
    """
    Generates a Microsoft Word document based on the structured data provided.
    
    document_data format:
    {
        "title": "Document Title",
        "sections": [
            {
                "heading": "Section 1",
                "paragraphs": ["Paragraph 1 text...", "Paragraph 2 text..."]
            }
        ]
    }
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    doc = Document()
    
    # Add title
    title = document_data.get("title", "Generated Document")
    doc.add_heading(title, 0)
    
    # Add sections
    for section in document_data.get("sections", []):
        heading = section.get("heading", "")
        if heading:
            doc.add_heading(heading, level=1)
            
        for paragraph_text in section.get("paragraphs", []):
            if paragraph_text:
                doc.add_paragraph(paragraph_text)
                
    # Save document
    filename = f"{title.replace(' ', '_').lower()}_{uuid.uuid4().hex[:6]}.docx"
    
    # Remove any invalid characters from filename
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '')
        
    filepath = os.path.join(output_dir, filename)
    doc.save(filepath)
    
    return filepath
