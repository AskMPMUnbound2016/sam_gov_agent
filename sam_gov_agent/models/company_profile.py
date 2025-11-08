"""Company profile data model."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class CompanyProfile(BaseModel):
    """Company profile with capabilities and preferences."""

    company_name: str = Field(..., description="Company name")

    # Technical capabilities
    naics_codes: List[str] = Field(
        default_factory=list,
        description="Primary and secondary NAICS codes"
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Key capabilities and service keywords"
    )
    capabilities: List[str] = Field(
        default_factory=list,
        description="Specific technical capabilities"
    )
    certifications: List[str] = Field(
        default_factory=list,
        description="Company certifications (ISO, CMMI, etc.)"
    )

    # Set-aside eligibility
    set_asides: List[str] = Field(
        default_factory=list,
        description="Set-aside eligibilities (8(a), SDVOSB, WOSB, etc.)"
    )

    # Strategic preferences
    preferred_agencies: List[str] = Field(
        default_factory=list,
        description="Preferred government agencies"
    )
    contract_vehicles: List[str] = Field(
        default_factory=list,
        description="Available contract vehicles (GSA Schedule, GWAC, etc.)"
    )
    geographic_preferences: List[str] = Field(
        default_factory=list,
        description="Preferred geographic locations"
    )

    # Contract value preferences
    contract_value_range: tuple[int, int] = Field(
        default=(0, 100_000_000),
        description="Preferred contract value range (min, max)"
    )

    # Past performance
    past_performance_domains: List[str] = Field(
        default_factory=list,
        description="Domains with proven past performance"
    )

    # Resource constraints
    min_response_days: int = Field(
        default=14,
        description="Minimum days needed to prepare response"
    )

    # Teaming preferences
    open_to_teaming: bool = Field(
        default=True,
        description="Willing to team with other companies"
    )
    teaming_preferences: Dict[str, Any] = Field(
        default_factory=dict,
        description="Preferences for teaming arrangements"
    )

    @field_validator("naics_codes")
    @classmethod
    def validate_naics_codes(cls, v: List[str]) -> List[str]:
        """Validate NAICS codes format."""
        for code in v:
            if not code.isdigit() or len(code) != 6:
                raise ValueError(f"Invalid NAICS code: {code}. Must be 6 digits.")
        return v

    @field_validator("contract_value_range")
    @classmethod
    def validate_contract_range(cls, v: tuple[int, int]) -> tuple[int, int]:
        """Validate contract value range."""
        if v[0] < 0:
            raise ValueError("Minimum contract value must be non-negative")
        if v[1] < v[0]:
            raise ValueError("Maximum contract value must be >= minimum")
        return v

    def to_search_text(self) -> str:
        """Convert profile to searchable text for RAG embedding."""
        parts = [
            f"Company: {self.company_name}",
            f"NAICS Codes: {', '.join(self.naics_codes)}",
            f"Keywords: {', '.join(self.keywords)}",
            f"Capabilities: {', '.join(self.capabilities)}",
            f"Certifications: {', '.join(self.certifications)}",
            f"Set-Asides: {', '.join(self.set_asides)}",
            f"Preferred Agencies: {', '.join(self.preferred_agencies)}",
            f"Past Performance: {', '.join(self.past_performance_domains)}",
        ]
        return " | ".join(parts)

    @classmethod
    def from_json_file(cls, filepath: str) -> "CompanyProfile":
        """Load company profile from JSON file."""
        import json
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls(**data)

    def to_json_file(self, filepath: str) -> None:
        """Save company profile to JSON file."""
        import json
        with open(filepath, 'w') as f:
            json.dump(self.model_dump(), f, indent=2)
