"""Tests for data models."""

import pytest
from datetime import date

from sam_gov_agent.models import (
    CompanyProfile,
    Opportunity,
    OpportunityScore,
    OpportunityCategory,
    ScoredOpportunity,
)


class TestCompanyProfile:
    """Tests for CompanyProfile model."""

    def test_create_profile(self):
        """Test creating a company profile."""
        profile = CompanyProfile(
            company_name="Test Company",
            naics_codes=["541512"],
            keywords=["software", "cloud"],
            set_asides=["8(a)"],
            preferred_agencies=["DOD"],
        )

        assert profile.company_name == "Test Company"
        assert "541512" in profile.naics_codes
        assert "software" in profile.keywords

    def test_invalid_naics_code(self):
        """Test that invalid NAICS code raises error."""
        with pytest.raises(ValueError):
            CompanyProfile(
                company_name="Test",
                naics_codes=["123"],  # Too short
            )

    def test_to_search_text(self):
        """Test converting profile to search text."""
        profile = CompanyProfile(
            company_name="Test Company",
            naics_codes=["541512"],
            keywords=["software"],
        )

        text = profile.to_search_text()
        assert "Test Company" in text
        assert "541512" in text
        assert "software" in text


class TestOpportunity:
    """Tests for Opportunity model."""

    def test_create_opportunity(self):
        """Test creating an opportunity."""
        opp = Opportunity(
            solicitation_number="SOL-001",
            title="Test Opportunity",
            agency="DOD",
            naics_code="541512",
        )

        assert opp.solicitation_number == "SOL-001"
        assert opp.title == "Test Opportunity"
        assert opp.agency == "DOD"

    def test_days_until_deadline(self):
        """Test calculating days until deadline."""
        opp = Opportunity(
            solicitation_number="SOL-001",
            title="Test",
            response_deadline=date(2024, 12, 31),
        )

        days = opp.days_until_deadline(reference_date=date(2024, 12, 1))
        assert days == 30

    def test_to_search_text(self):
        """Test converting opportunity to search text."""
        opp = Opportunity(
            solicitation_number="SOL-001",
            title="Cloud Services",
            agency="DOD",
            description="Need cloud migration services",
        )

        text = opp.to_search_text()
        assert "Cloud Services" in text
        assert "DOD" in text
        assert "cloud migration" in text

    def test_from_dict(self):
        """Test creating opportunity from dictionary."""
        data = {
            "solicitation_number": "SOL-001",
            "title": "Test",
            "agency": "DOD",
            "contract_value": 1000000,
        }

        opp = Opportunity.from_dict(data)
        assert opp.solicitation_number == "SOL-001"
        assert opp.contract_value == 1000000


class TestOpportunityScore:
    """Tests for OpportunityScore model."""

    def test_calculate_category_prime_target(self):
        """Test category calculation for prime target."""
        category = OpportunityScore.calculate_category(85.0)
        assert category == OpportunityCategory.PRIME_TARGET

    def test_calculate_category_strong_candidate(self):
        """Test category calculation for strong candidate."""
        category = OpportunityScore.calculate_category(65.0)
        assert category == OpportunityCategory.STRONG_CANDIDATE

    def test_calculate_category_teaming(self):
        """Test category calculation for teaming opportunity."""
        category = OpportunityScore.calculate_category(45.0)
        assert category == OpportunityCategory.TEAMING_OPPORTUNITY

    def test_calculate_category_watch(self):
        """Test category calculation for watch."""
        category = OpportunityScore.calculate_category(25.0)
        assert category == OpportunityCategory.WATCH

    def test_calculate_category_pass(self):
        """Test category calculation for pass."""
        category = OpportunityScore.calculate_category(10.0)
        assert category == OpportunityCategory.PASS


class TestScoredOpportunity:
    """Tests for ScoredOpportunity model."""

    def test_comparison(self):
        """Test comparison operators for sorting."""
        opp1 = Opportunity(solicitation_number="1", title="Test 1")
        opp2 = Opportunity(solicitation_number="2", title="Test 2")

        score1 = OpportunityScore(
            technical_fit_score=80,
            strategic_value_score=70,
            pursuit_feasibility_score=60,
            overall_score=75,
            category=OpportunityCategory.STRONG_CANDIDATE,
        )

        score2 = OpportunityScore(
            technical_fit_score=90,
            strategic_value_score=85,
            pursuit_feasibility_score=80,
            overall_score=87,
            category=OpportunityCategory.PRIME_TARGET,
        )

        scored1 = ScoredOpportunity(opportunity=opp1, score=score1)
        scored2 = ScoredOpportunity(opportunity=opp2, score=score2)

        assert scored2 > scored1
        assert scored1 < scored2

        # Test sorting
        opportunities = [scored1, scored2]
        opportunities.sort(reverse=True)
        assert opportunities[0] == scored2
