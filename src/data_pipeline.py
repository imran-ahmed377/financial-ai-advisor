"""
Data pipeline for parsing, validating, and normalizing transaction data.

Handles:
- CSV/JSON parsing with encoding detection
- Schema validation using Pydantic
- Data normalization (dates, amounts, categories)
- Error handling and validation reporting
"""

import pandas as pd
import json
import chardet
from datetime import datetime
from pydantic import BaseModel, validator, ValidationError
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

# Define the Transaction data model using Pydantic
class TransactionModel(BaseModel):
    """Pydantic model for validating transaction data."""
    
    date: str  # Will be converted to ISO format
    category: str
    amount: float
    description: Optional[str] = None
    transaction_type: Optional[str] = "expense"
    
    @validator('date', pre=True)
    def validate_date(cls, v):
        """Validate and normalize date to ISO format."""
        if not v:
            raise ValueError("Date is required")
        
        # Try multiple date formats
        date_formats = [
            "%Y-%m-%d",      # ISO format
            "%m/%d/%Y",      # US format
            "%d/%m/%Y",      # EU format
            "%Y/%m/%d",      # Alternative ISO
            "%m-%d-%Y",      # US with dashes
            "%d-%m-%Y",      # EU with dashes
        ]
        
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(str(v).strip(), fmt)
                return parsed_date.strftime("%Y-%m-%d")  # Return in ISO format
            except ValueError:
                continue
        
        raise ValueError(f"Invalid date format: {v}")
    
    @validator('category', pre=True)
    def validate_category(cls, v):
        """Validate and normalize category."""
        if not v:
            raise ValueError("Category is required")
        return str(v).strip().lower()
    
    @validator('amount', pre=True)
    def validate_amount(cls, v):
        """Validate and convert amount to float."""
        if v is None or v == "":
            raise ValueError("Amount is required")
        try:
            amount = float(str(v).replace("$", "").replace(",", "").strip())
            if amount == 0:
                raise ValueError("Amount cannot be zero")
            return abs(amount)  # Ensure positive values
        except (ValueError, TypeError):
            raise ValueError(f"Invalid amount: {v}")
    
    @validator('description', pre=True, always=True)
    def validate_description(cls, v):
        """Validate and normalize description."""
        if v is None or v == "":
            return "No description"
        return str(v).strip()


class ValidationReport:
    """Report of validation results."""
    
    def __init__(self):
        self.valid_rows: List[Dict] = []
        self.invalid_rows: List[Dict] = []
        self.errors: List[Dict] = []
    
    def add_valid(self, row_index: int, data: Dict):
        """Add a valid row."""
        self.valid_rows.append({"row": row_index, **data})
    
    def add_invalid(self, row_index: int, data: Dict, error: str):
        """Add an invalid row with error."""
        self.invalid_rows.append({"row": row_index, "data": data, "error": error})
        self.errors.append({"row": row_index, "error": error})
    
    def summary(self) -> Dict:
        """Return summary statistics."""
        return {
            "total_rows": len(self.valid_rows) + len(self.invalid_rows),
            "valid_rows": len(self.valid_rows),
            "invalid_rows": len(self.invalid_rows),
            "success_rate": f"{(len(self.valid_rows) / max(1, len(self.valid_rows) + len(self.invalid_rows))) * 100:.1f}%"
        }
    
    def to_dict(self) -> Dict:
        """Convert report to dictionary."""
        return {
            "summary": self.summary(),
            "valid_data": self.valid_rows,
            "invalid_data": self.invalid_rows,
            "errors": self.errors
        }


def detect_encoding(file_bytes: bytes) -> str:
    """Detect file encoding using chardet."""
    result = chardet.detect(file_bytes)
    return result.get('encoding', 'utf-8')


def load_csv(filepath: str) -> Tuple[pd.DataFrame, str]:
    """
    Load and parse CSV file with encoding detection.
    
    Args:
        filepath: Path to CSV file
    
    Returns:
        Tuple of (DataFrame, encoding used)
    
    Raises:
        Exception: If file cannot be read
    """
    try:
        # Read file bytes for encoding detection
        with open(filepath, 'rb') as f:
            raw_data = f.read()
        
        encoding = detect_encoding(raw_data)
        logger.info(f"Detected encoding: {encoding}")
        
        # Load CSV with detected encoding
        df = pd.read_csv(filepath, encoding=encoding, dtype={'date': str, 'amount': str})
        
        # Standardize column names (lowercase, strip whitespace)
        df.columns = df.columns.str.strip().str.lower()
        
        logger.info(f"Loaded CSV with {len(df)} rows and columns: {list(df.columns)}")
        return df, encoding
    
    except Exception as e:
        logger.error(f"Error loading CSV: {str(e)}")
        raise


def load_json(filepath: str) -> Tuple[List[Dict], str]:
    """
    Load and parse JSON file with encoding detection.
    
    Args:
        filepath: Path to JSON file
    
    Returns:
        Tuple of (list of records, encoding used)
    
    Raises:
        Exception: If file cannot be read
    """
    try:
        # Read file bytes for encoding detection
        with open(filepath, 'rb') as f:
            raw_data = f.read()
        
        encoding = detect_encoding(raw_data)
        logger.info(f"Detected encoding: {encoding}")
        
        # Load JSON with detected encoding
        data = json.loads(raw_data.decode(encoding))
        
        # Ensure it's a list
        if isinstance(data, dict):
            # If dict, try to get array property
            if 'transactions' in data:
                data = data['transactions']
            elif 'records' in data:
                data = data['records']
            else:
                data = [data]
        
        # Standardize column names in each record
        normalized_data = []
        for record in data:
            normalized_record = {k.strip().lower(): v for k, v in record.items()}
            normalized_data.append(normalized_record)
        
        logger.info(f"Loaded JSON with {len(normalized_data)} records")
        return normalized_data, encoding
    
    except Exception as e:
        logger.error(f"Error loading JSON: {str(e)}")
        raise


def validate_transactions(data: List[Dict]) -> ValidationReport:
    """
    Validate transaction data against schema using Pydantic.
    
    Args:
        data: List of transaction dictionaries
    
    Returns:
        ValidationReport with valid and invalid rows
    """
    report = ValidationReport()
    
    for index, row in enumerate(data, start=1):
        try:
            # Create a Pydantic model instance (validates automatically)
            transaction = TransactionModel(**row)
            # Convert to dict if valid
            report.add_valid(index, transaction.dict())
        
        except ValidationError as e:
            # Collect all validation errors for this row
            errors = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
            error_message = " | ".join(errors)
            report.add_invalid(index, row, error_message)
            logger.warning(f"Row {index} validation failed: {error_message}")
        
        except Exception as e:
            report.add_invalid(index, row, str(e))
            logger.warning(f"Row {index} error: {str(e)}")
    
    logger.info(f"Validation complete. Summary: {report.summary()}")
    return report


def normalize_data(data: List[Dict]) -> List[Dict]:
    """
    Normalize list of transaction dictionaries.
    
    Args:
        data: List of transaction dictionaries
    
    Returns:
        List of normalized transactions
    """
    normalized = []
    
    for row in data:
        try:
            # Use Pydantic model for normalization
            transaction = TransactionModel(**row)
            normalized.append(transaction.dict())
        except ValidationError as e:
            logger.warning(f"Skipping invalid row: {e}")
            continue
    
    logger.info(f"Normalized {len(normalized)} transactions")
    return normalized


def process_upload(filepath: str, file_type: str = "csv") -> Tuple[List[Dict], ValidationReport]:
    """
    End-to-end processing: load file → validate → normalize.
    
    Args:
        filepath: Path to data file
        file_type: File type ('csv' or 'json')
    
    Returns:
        Tuple of (validated_normalized_data, validation_report)
    """
    logger.info(f"Processing {file_type.upper()} file: {filepath}")
    
    try:
        # Load file
        if file_type.lower() == "csv":
            df, encoding = load_csv(filepath)
            data = df.to_dict('records')
        elif file_type.lower() == "json":
            data, encoding = load_json(filepath)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        # Validate
        report = validate_transactions(data)
        
        # Return only valid records
        return report.valid_rows, report
    
    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        raise
