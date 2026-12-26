from app.schemas.auth import CandidateUpdateSchema
import pytest
from pydantic import ValidationError
from app.schemas.auth import CandidateRegisterSchema

class TestAuth:
    def test_candidate_update_schema(self):
        # Create an instance of CandidateUpdateSchema with valid data
        update_data = {
            "phone_number": "1234567890"
        }
        schema = CandidateUpdateSchema(**update_data)

        # Assert that the schema instance has the expected values
        assert schema.phone_number == "1234567890"

    def test_candidate_register_schema_invalid_password(self):
        # Create an instance of CandidateRegisterSchema with invalid data
        register_data = {
            "email": "john.doe@example.com",
            "password": 123,
            "full_name": "John Doe",
            "phone_number": "1234567890"
        }

        # Assert that a ValidationError is raised when creating the schema instance
        with pytest.raises(ValidationError):
            CandidateRegisterSchema(**register_data)

    def test_candidate_register_schema_valid_data(self):
        # Create an instance of CandidateRegisterSchema with valid data
        register_data = {
            "email": "john.doe@example.com",
            "password": "Python123",
            "full_name": "John Doe",
            "phone_number": "1234567890"
        }
        schema = CandidateRegisterSchema(**register_data)

        # Assert that the schema instance has the expected values
        assert schema.email == "john.doe@example.com"
        assert schema.password == "Python123"
        assert schema.full_name == "John Doe"
        assert schema.phone_number == "1234567890"