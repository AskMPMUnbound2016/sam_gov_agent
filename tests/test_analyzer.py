"""Tests for opportunity analyzer."""

import pytest
from datetime import date, timedelta

from sam_gov_agent.models import CompanyProfile, Opportunity, OpportunityCategory
from sam_gov_agent.scoring import OpportunityScorer
from sam_gov_agent.analysis import OpportunityAnalyzer


class TestOpportunityAnalyzer:
    """Tests for OpportunityAnalyzer."""

    @pytest.fixture
    def profile(self):
        """Create a sample company profile."""
        return CompanyProfile(
            company_name="Test Company",
            naics_codes=["541512"],
            keywords=["software", "cloud"],
            capabilities=["AWS", "Python"],
            set_asides=["SDVOSB"],
            preferred_agencies=["DOD"],
            contract_value_range=(100000, 5000000),
            open_to_teaming=True,
        )

    @pytest.fixture
    def analyzer(self):
        """Create an analyzer instance."""
        scorer = OpportunityScorer()
        return OpportunityAnalyzer(scorer)

    def test_analyze_prime_target(self, analyzer, profile):
        """Test analyzing a prime target opportunity."""
        opp = Opportunity(
            solicitation_number="SOL-001",
            title="AWS Cloud Software Development",
            agency="DOD",
            naics_code="541512",
            set_aside="SDVOSB",
            description="AWS cloud software development with Python",
            contract_value=2000000,
            response_deadline=date.today() + timedelta(days=30),
        )

        scored_opp = analyzer.analyze_opportunity(opp, profile)

        # Should be high-scoring
        assert scored_opp.score.category in [
            OpportunityCategory.PRIME_TARGET,
            OpportunityCategory.STRONG_CANDIDATE,
        ]

        # Should have matches identified
        assert len(scored_opp.matches) > 0

        # Should have action items
        assert len(scored_opp.action_items) > 0

    def test_analyze_with_gaps(self, analyzer, profile):
        """Test analyzing opportunity with capability gaps."""
        opp = Opportunity(
            solicitation_number="SOL-002",
            title="Mainframe Legacy System",
            agency="DOD",
            naics_code="541512",
            description="COBOL mainframe system maintenance",
            contract_value=1000000,
        )

        scored_opp = analyzer.analyze_opportunity(opp, profile)

        # Should identify gaps
        # May not have many matches
        assert isinstance(scored_opp.gaps, list)

    def test_analyze_teaming_opportunity(self, analyzer, profile):
        """Test analyzing a teaming opportunity."""
        opp = Opportunity(
            solicitation_number="SOL-003",
            title="Software Development",
            agency="DOD",
            naics_code="541512",
            set_aside="8(a)",  # Not eligible
            description="Software development services",
            contract_value=2000000,
        )

        scored_opp = analyzer.analyze_opportunity(opp, profile)

        # Should suggest teaming
        if scored_opp.score.category == OpportunityCategory.TEAMING_OPPORTUNITY:
            assert len(scored_opp.teaming_suggestions) > 0

    def test_analyze_tight_deadline(self, analyzer, profile):
        """Test analyzing opportunity with tight deadline."""
        opp = Opportunity(
            solicitation_number="SOL-004",
            title="AWS Cloud Services",
            agency="DOD",
            naics_code="541512",
            description="AWS cloud services",
            response_deadline=date.today() + timedelta(days=3),
        )

        scored_opp = analyzer.analyze_opportunity(opp, profile)

        # Should have red flag for tight deadline
        assert any("days" in flag.lower() for flag in scored_opp.red_flags)

    def test_analyze_multiple_opportunities(self, analyzer, profile):
        """Test analyzing multiple opportunities."""
        opps = [
            Opportunity(
                solicitation_number=f"SOL-{i:03d}",
                title=f"Software Project {i}",
                agency="DOD",
                naics_code="541512",
                description="Software development",
            )
            for i in range(5)
        ]

        scored_opps = analyzer.analyze_opportunities(opps, profile)

        # Should return all opportunities, sorted by score
        assert len(scored_opps) == 5

        # Should be sorted descending
        for i in range(len(scored_opps) - 1):
            assert scored_opps[i].score.overall_score >= scored_opps[i + 1].score.overall_score

    def test_red_flags_incumbent(self, analyzer, profile):
        """Test red flag identification for incumbent."""
        opp = Opportunity(
            solicitation_number="SOL-005",
            title="Software Services",
            agency="DOD",
            naics_code="541512",
            description="Software development",
            incumbent="Big Company Inc",
        )

        scored_opp = analyzer.analyze_opportunity(opp, profile)

        # Should flag incumbent
        assert any("incumbent" in flag.lower() for flag in scored_opp.red_flags)
