"""Opportunity data model."""

from datetime import datetime, date
from typing import Optional, Dict, Any, List
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class OpportunityCategory(str, Enum):
    """Opportunity category based on overall score."""
    PRIME_TARGET = "PRIME TARGET"
    STRONG_CANDIDATE = "STRONG CANDIDATE"
    TEAMING_OPPORTUNITY = "TEAMING OPPORTUNITY"
    WATCH = "WATCH"
    PASS = "PASS"


class Opportunity(BaseModel):
    """SAM.gov contract opportunity."""

    # Required fields
    solicitation_number: str = Field(..., description="Unique solicitation identifier")
    title: str = Field(..., description="Opportunity title")

    # Agency information
    agency: Optional[str] = Field(None, description="Government agency")
    office: Optional[str] = Field(None, description="Specific office")

    # Dates
    posted_date: Optional[date] = Field(None, description="Date posted")
    response_deadline: Optional[date] = Field(None, description="Response deadline")

    # Classification
    naics_code: Optional[str] = Field(None, description="Primary NAICS code")
    set_aside: Optional[str] = Field(None, description="Set-aside type")

    # Description
    description: str = Field(default="", description="Full opportunity description")

    # Contract details
    contract_value: Optional[float] = Field(None, description="Estimated contract value")
    contract_type: Optional[str] = Field(None, description="Contract type (FFP, T&M, etc.)")
    place_of_performance: Optional[str] = Field(None, description="Location")

    # Additional metadata
    contract_vehicle: Optional[str] = Field(None, description="Contract vehicle if specified")
    incumbent: Optional[str] = Field(None, description="Incumbent contractor if known")

    # Raw data storage
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata from source"
    )

    @field_validator("naics_code")
    @classmethod
    def validate_naics_code(cls, v: Optional[str]) -> Optional[str]:
        """Validate NAICS code format."""
        if v and (not v.isdigit() or len(v) != 6):
            # Be lenient with NAICS codes from real data
            return v
        return v

    def days_until_deadline(self, reference_date: Optional[date] = None) -> Optional[int]:
        """Calculate days until response deadline."""
        if not self.response_deadline:
            return None

        ref = reference_date or date.today()
        delta = self.response_deadline - ref
        return delta.days

    def to_search_text(self) -> str:
        """Convert opportunity to searchable text for RAG embedding."""
        parts = [
            f"Title: {self.title}",
            f"Solicitation: {self.solicitation_number}",
        ]

        if self.agency:
            parts.append(f"Agency: {self.agency}")
        if self.office:
            parts.append(f"Office: {self.office}")
        if self.naics_code:
            parts.append(f"NAICS: {self.naics_code}")
        if self.set_aside:
            parts.append(f"Set-Aside: {self.set_aside}")
        if self.description:
            parts.append(f"Description: {self.description}")
        if self.place_of_performance:
            parts.append(f"Location: {self.place_of_performance}")

        return " | ".join(parts)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Opportunity":
        """Create opportunity from dictionary, handling various field names."""
        # Map common field variations
        field_mappings = {
            'solicitation_number': ['solicitationNumber', 'solicitation_id', 'notice_id'],
            'posted_date': ['postedDate', 'date_posted', 'posted'],
            'response_deadline': ['responseDeadline', 'deadline', 'response_date', 'due_date'],
            'naics_code': ['naicsCode', 'naics'],
            'set_aside': ['setAside', 'set_aside_type'],
            'contract_value': ['contractValue', 'award_amount', 'value'],
            'contract_type': ['contractType', 'type'],
            'place_of_performance': ['placeOfPerformance', 'pop', 'location'],
            'contract_vehicle': ['contractVehicle', 'vehicle'],
        }

        normalized = {}
        for std_field, variations in field_mappings.items():
            for var in variations:
                if var in data:
                    normalized[std_field] = data[var]
                    break

        # Handle direct mappings
        for field in ['solicitation_number', 'title', 'agency', 'office', 'description', 'incumbent']:
            if field in data:
                normalized[field] = data[field]

        # Store everything else in metadata
        normalized['metadata'] = {
            k: v for k, v in data.items()
            if k not in normalized and not k.startswith('_')
        }

        return cls(**normalized)


class OpportunityScore(BaseModel):
    """Detailed scoring breakdown for an opportunity."""

    technical_fit_score: float = Field(..., ge=0, le=100, description="Technical fit (0-100)")
    strategic_value_score: float = Field(..., ge=0, le=100, description="Strategic value (0-100)")
    pursuit_feasibility_score: float = Field(..., ge=0, le=100, description="Pursuit feasibility (0-100)")

    overall_score: float = Field(..., ge=0, le=100, description="Weighted overall score")
    category: OpportunityCategory = Field(..., description="Opportunity category")

    # Detailed breakdowns
    technical_fit_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Technical fit scoring details"
    )
    strategic_value_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Strategic value scoring details"
    )
    pursuit_feasibility_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Pursuit feasibility scoring details"
    )

    @classmethod
    def calculate_category(cls, overall_score: float) -> OpportunityCategory:
        """Determine category based on overall score."""
        if overall_score >= 80:
            return OpportunityCategory.PRIME_TARGET
        elif overall_score >= 60:
            return OpportunityCategory.STRONG_CANDIDATE
        elif overall_score >= 40:
            return OpportunityCategory.TEAMING_OPPORTUNITY
        elif overall_score >= 20:
            return OpportunityCategory.WATCH
        else:
            return OpportunityCategory.PASS


class ScoredOpportunity(BaseModel):
    """Opportunity with its calculated score."""

    opportunity: Opportunity
    score: OpportunityScore

    # Analysis results
    matches: List[str] = Field(
        default_factory=list,
        description="Why this opportunity matches"
    )
    gaps: List[str] = Field(
        default_factory=list,
        description="Capability gaps"
    )
    red_flags: List[str] = Field(
        default_factory=list,
        description="Potential issues"
    )
    action_items: List[str] = Field(
        default_factory=list,
        description="Recommended next steps"
    )
    teaming_suggestions: List[str] = Field(
        default_factory=list,
        description="Suggested teaming partners for gaps"
    )

    def __lt__(self, other: "ScoredOpportunity") -> bool:
        """Compare by score for sorting."""
        return self.score.overall_score < other.score.overall_score

    def __le__(self, other: "ScoredOpportunity") -> bool:
        """Compare by score for sorting."""
        return self.score.overall_score <= other.score.overall_score

    def __gt__(self, other: "ScoredOpportunity") -> bool:
        """Compare by score for sorting."""
        return self.score.overall_score > other.score.overall_score

    def __ge__(self, other: "ScoredOpportunity") -> bool:
        """Compare by score for sorting."""
        return self.score.overall_score >= other.score.overall_score
