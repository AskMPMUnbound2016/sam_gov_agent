"""Tests for scoring engine."""

import pytest
from datetime import date, timedelta

from sam_gov_agent.models import CompanyProfile, Opportunity, OpportunityCategory
from sam_gov_agent.scoring import OpportunityScorer


class TestOpportunityScorer:
    """Tests for OpportunityScorer."""

    @pytest.fixture
    def profile(self):
        """Create a sample company profile."""
        return CompanyProfile(
            company_name="Test Company",
            naics_codes=["541512", "541519"],
            keywords=["software", "cloud", "cybersecurity"],
            capabilities=["AWS", "Python", "Security"],
            set_asides=["8(a)", "SDVOSB"],
            preferred_agencies=["DOD", "DHS"],
            contract_value_range=(100000, 5000000),
            past_performance_domains=["software development", "cloud migration"],
            min_response_days=14,
        )

    @pytest.fixture
    def scorer(self):
        """Create a scorer instance."""
        return OpportunityScorer()

    def test_perfect_match(self, scorer, profile):
        """Test scoring a perfect match opportunity."""
        opp = Opportunity(
            solicitation_number="SOL-001",
            title="Cloud Software Development with Cybersecurity",
            agency="DOD",
            naics_code="541512",
            set_aside="SDVOSB",
            description="Need AWS cloud software development with Python and Security expertise",
            contract_value=2000000,
            response_deadline=date.today() + timedelta(days=30),
        )

        score = scorer.score_opportunity(opp, profile)

        # Should score very high
        assert score.overall_score >= 80
        assert score.category == OpportunityCategory.PRIME_TARGET
        assert score.technical_fit_score > 70
        assert score.strategic_value_score > 60

    def test_naics_mismatch(self, scorer, profile):
        """Test scoring with NAICS mismatch."""
        opp = Opportunity(
            solicitation_number="SOL-002",
            title="Construction Services",
            agency="DOD",
            naics_code="236220",  # Construction - not a match
            description="Building construction services",
            contract_value=2000000,
        )

        score = scorer.score_opportunity(opp, profile)

        # Technical fit should be low due to NAICS mismatch
        assert score.technical_fit_score < 50

    def test_set_aside_ineligible(self, scorer, profile):
        """Test scoring when ineligible for set-aside."""
        opp = Opportunity(
            solicitation_number="SOL-003",
            title="Cloud Software Development",
            agency="DOD",
            naics_code="541512",
            set_aside="WOSB",  # Not in profile
            description="Cloud software services",
            contract_value=2000000,
        )

        score = scorer.score_opportunity(opp, profile)

        # Should have lower technical fit due to ineligible set-aside
        assert "setaside_match" in score.technical_fit_details
        assert score.technical_fit_details["setaside_match"] is False

    def test_tight_deadline(self, scorer, profile):
        """Test scoring with tight deadline."""
        opp = Opportunity(
            solicitation_number="SOL-004",
            title="Cloud Software Development",
            agency="DOD",
            naics_code="541512",
            description="Cloud software services",
            response_deadline=date.today() + timedelta(days=5),  # Very tight
        )

        score = scorer.score_opportunity(opp, profile)

        # Feasibility should be low due to tight deadline
        assert score.pursuit_feasibility_score < 60
        assert score.pursuit_feasibility_details["timeline"] in ["tight", "insufficient"]

    def test_contract_value_too_high(self, scorer, profile):
        """Test scoring when contract value exceeds maximum."""
        opp = Opportunity(
            solicitation_number="SOL-005",
            title="Cloud Software Development",
            agency="DOD",
            naics_code="541512",
            description="Large enterprise cloud migration",
            contract_value=20000000,  # Above max of 5M
        )

        score = scorer.score_opportunity(opp, profile)

        # Should note value is too large
        assert score.technical_fit_details["value_match"] == "too_large"

    def test_preferred_agency(self, scorer, profile):
        """Test scoring with preferred agency."""
        opp1 = Opportunity(
            solicitation_number="SOL-006",
            title="Software Services",
            agency="DOD",  # Preferred
            naics_code="541512",
            description="Software development",
        )

        opp2 = Opportunity(
            solicitation_number="SOL-007",
            title="Software Services",
            agency="NASA",  # Not preferred
            naics_code="541512",
            description="Software development",
        )

        score1 = scorer.score_opportunity(opp1, profile)
        score2 = scorer.score_opportunity(opp2, profile)

        # Preferred agency should have higher strategic value
        assert score1.strategic_value_score > score2.strategic_value_score

    def test_keyword_matching(self, scorer, profile):
        """Test keyword matching in scoring."""
        opp = Opportunity(
            solicitation_number="SOL-008",
            title="Cloud Cybersecurity Software",
            agency="DOD",
            naics_code="541512",
            description="Need cloud-based cybersecurity software solution",
        )

        score = scorer.score_opportunity(opp, profile)

        # Should have good keyword matches
        matched_keywords = score.technical_fit_details.get("matched_keywords", [])
        assert len(matched_keywords) >= 2  # Should match "cloud" and "cybersecurity"
        assert "cloud" in [kw.lower() for kw in matched_keywords]

    def test_custom_weights(self, profile):
        """Test scorer with custom weights."""
        scorer = OpportunityScorer(
            technical_weight=60,
            strategic_weight=25,
            feasibility_weight=15,
        )

        opp = Opportunity(
            solicitation_number="SOL-009",
            title="Software Services",
            agency="DOD",
            naics_code="541512",
            description="Software development",
        )

        score = scorer.score_opportunity(opp, profile)

        # Verify weights are applied (should still get valid score)
        assert 0 <= score.overall_score <= 100
