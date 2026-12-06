import os
import uuid
from config import Config


def allowed_file(filename):
    """Check if the file extension is allowed."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def save_upload(file_storage):
    """Save an uploaded file to the upload folder.

    Returns:
        tuple: (filepath, display_name, filetype)
        - filepath: full path to saved file
        - display_name: original filename (for display)
        - filetype: 'pdf' or 'docx'
    """
    raw_filename = file_storage.filename or 'unknown'
    display_name = raw_filename
    # Get extension from ORIGINAL filename (before secure_filename strips non-ASCII)
    ext = raw_filename.rsplit('.', 1)[1].lower() if '.' in raw_filename else ''

    # Use unique name with preserved extension for storage
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(Config.UPLOAD_FOLDER, unique_name)

    # Ensure upload folder exists
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    file_storage.save(filepath)

    # Determine file type from extension
    if ext == 'pdf':
        filetype = 'pdf'
    elif ext == 'docx':
        filetype = 'docx'
    else:
        filetype = 'unknown'

    return filepath, display_name, filetype


def extract_text_from_pdf(filepath):
    """Extract text content from a PDF file."""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return '\n\n'.join(text_parts)
    except ImportError:
        raise RuntimeError("pdfplumber is not installed. Run: pip install pdfplumber")
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from PDF: {str(e)}")


def extract_text_from_docx(filepath):
    """Extract text content from a DOCX file."""
    try:
        from docx import Document
        doc = Document(filepath)
        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join(cell.text for cell in row.cells if cell.text.strip())
                if row_text.strip():
                    text_parts.append(row_text)
        return '\n'.join(text_parts)
    except ImportError:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx")
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from DOCX: {str(e)}")


def extract_text_from_file(filepath, filetype):
    """Extract text from a PDF or DOCX file.

    Args:
        filepath: Full path to the file
        filetype: 'pdf' or 'docx'

    Returns:
        str: Extracted text content
    """
    if filetype == 'pdf':
        return extract_text_from_pdf(filepath)
    elif filetype == 'docx':
        return extract_text_from_docx(filepath)
    else:
        return ''


def cleanup_file(filepath):
    """Delete a file from the filesystem."""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except OSError:
        pass  # File may already be deleted or inaccessible
