from pydantic import BaseModel, ValidationError, Field
import json
from typing import Dict, Any, Optional, Union, NamedTuple
import re

class ValidationResult(NamedTuple):
    """Container for validation results with detailed error information"""
    is_valid: bool
    data: Any = None
    errors: list[str] = None  # More specific type hint


def clean_json_response(response: str) -> str:
    """
    Clean JSON response by removing markdown code blocks and extra whitespace
    
    Args:
        response (str): Raw response that might contain markdown code blocks
        
    Returns:
        str: Cleaned JSON string
    """
    start_markers = [ "##JSON FORMAT\n```", "##JSON FORMAT```", "##json format","#json format","#json","```json:", "```json", "```"]
    end_marker = "```"

    for start_marker in start_markers:
        start_index = response.lower().find(start_marker)
        if start_index != -1:
            start_index += len(start_marker)
            content_after_start = response[start_index:]
            end_index = content_after_start.find(end_marker)
            if end_index != -1:
                result_text = content_after_start[:end_index].strip()
                return result_text

    result_text = response

    return result_text

def validate_json(
    json_input: Union[str, dict, BaseModel], 
    model_class: type[BaseModel],  # More specific type hint
    return_model: bool = True
) -> ValidationResult:
    """
    Universal function to validate JSON data against a Pydantic schema
    
    Args:
        json_input: JSON string, dict, or Pydantic model instance
        model_class: The Pydantic BaseModel class to validate against
        return_model: If True, returns the validated model; if False, returns JSON string
        
    Returns:
        ValidationResult with validation status and parsed data or errors
    """
    errors = []
    
    try:
        # Handle different input types
        if isinstance(json_input, BaseModel):
            # Input is already a model instance - convert to JSON first
            json_string = json_input.model_dump_json()
            print("=====")
            print(json_string)
            json_data = json.loads(json_string)
        elif isinstance(json_input, str):
            # Input is a JSON string - parse it
            try:
                json_data = json.loads(json_input)
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON format: {exc.msg} at line {exc.lineno}, column {exc.colno}")
                return ValidationResult(is_valid=False, data=None, errors=errors)
        elif isinstance(json_input, dict):
            # Input is already a dictionary
            json_data = json_input
        else:
            errors.append(f"Unsupported input type: {type(json_input)}")
            return ValidationResult(is_valid=False, data=None, errors=errors)
        
        # Validate against Pydantic schema
        try:
            validated_model = model_class.model_validate(json_data)
            
            # Return based on preference
            if return_model:
                return ValidationResult(is_valid=True, data=validated_model, errors=[])
            else:
                return ValidationResult(is_valid=True, data=validated_model.model_dump_json(), errors=[])
                
        except ValidationError as ve:
            for error in ve.errors():
                field_path = " -> ".join(str(loc) for loc in error['loc'])
                errors.append(f"Field '{field_path}': {error['msg']}")
            return ValidationResult(is_valid=False, data=None, errors=errors)
            
    except Exception as e:
        errors.append(f"Validation error: {e}")
        return ValidationResult(is_valid=False, data=None, errors=errors)


def validate_json_response(
    response_content: str, 
    schema_model: Optional[type[BaseModel]] = None
) -> ValidationResult:
    """Validate JSON response against schema if provided.
    
    Args:
        response_content (str): The response content from the model
        schema_model (type[BaseModel], optional): Pydantic model for validation
        
    Returns:
        ValidationResult: Validation result with status and data/errors
    """
    if schema_model is None:
        # No validation needed - return success
        return ValidationResult(is_valid=True, data=response_content, errors=[])
    
    try:
        # Validate the JSON response against the schema
        validation_result = validate_json(
            json_input=response_content,
            model_class=schema_model,
            return_model=True
        )
        return validation_result
    except Exception as e:
        return ValidationResult(
            is_valid=False, 
            data=None, 
            errors=[f"JSON validation error: {str(e)}"]
        )


# Example usage
# class CalendarEvent(BaseModel):
#     name: str = Field(..., min_length=1, description="Event name")
#     date: str = Field(..., min_length=1, description="Event date")  
#     participants: list[str] = Field(..., min_items=1, description="List of participants")

# def demonstrate_unified_validation():
#     """Demonstration of the unified validation function"""
    
#     # Test data
#     valid_json = '{"name": "Science Fair", "date": "Friday", "participants": ["Alice", "Bob"]}'
#     valid_dict = {"name": "Tech Conference", "date": "Monday", "participants": ["Charlie", "Dave"]}
#     invalid_json = '{"name": "", "participants": []}'  # Missing date, empty fields
    
#     print("## Unified Validation Tests")
    
#     # Test 1: JSON string input
#     result = validate_json(valid_json, CalendarEvent, return_model=True)
#     print(f"JSON string: {'✅ Passed' if result.is_valid else '❌ Failed'}")
#     if result.is_valid:
#         model_instance = result.data
#         print(f"  → {result.data.name} on {result.data.date}")
    
#     # Test 2: Dict input
#     result = validate_json(valid_dict, CalendarEvent, return_model=True)
#     print(f"Dict input: {'✅ Passed' if result.is_valid else '❌ Failed'}")
    
#     # Test 3: Model instance as input (output validation)
#     if 'model_instance' in locals():
#         result = validate_json(model_instance, CalendarEvent, return_model=False)
#         print(f"Model output: {'✅ Passed' if result.is_valid else '❌ Failed'}")
#         if result.is_valid:
#             print(f"  → Generated JSON: {result.data}")
    
#     # Test 4: Invalid input
#     result = validate_json(invalid_json, CalendarEvent, return_model=True)
#     print(f"Invalid JSON: {'✅ Correctly rejected' if not result.is_valid else '❌ Incorrectly accepted'}")
#     if not result.is_valid:
#         for error in result.errors:
#             print(f"  → {error}")

# if __name__ == "__main__":
#     demonstrate_unified_validation()
