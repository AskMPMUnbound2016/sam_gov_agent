"""Opportunity analyzer that generates insights and recommendations."""

from typing import List, Dict, Any
from datetime import date

from ..models import (
    Opportunity,
    CompanyProfile,
    ScoredOpportunity,
    OpportunityScore,
    OpportunityCategory,
)
from ..scoring import OpportunityScorer


class OpportunityAnalyzer:
    """Analyzes opportunities and generates actionable insights."""

    def __init__(self, scorer: OpportunityScorer):
        """Initialize analyzer.

        Args:
            scorer: Opportunity scorer instance
        """
        self.scorer = scorer

    def analyze_opportunity(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
    ) -> ScoredOpportunity:
        """Perform comprehensive analysis of an opportunity.

        Args:
            opportunity: Opportunity to analyze
            profile: Company profile

        Returns:
            ScoredOpportunity with detailed analysis
        """
        # Calculate score
        score = self.scorer.score_opportunity(opportunity, profile)

        # Generate insights
        matches = self._identify_matches(opportunity, profile, score)
        gaps = self._identify_gaps(opportunity, profile, score)
        red_flags = self._identify_red_flags(opportunity, profile, score)
        action_items = self._generate_action_items(opportunity, profile, score)
        teaming_suggestions = self._generate_teaming_suggestions(
            opportunity, profile, score, gaps
        )

        return ScoredOpportunity(
            opportunity=opportunity,
            score=score,
            matches=matches,
            gaps=gaps,
            red_flags=red_flags,
            action_items=action_items,
            teaming_suggestions=teaming_suggestions,
        )

    def analyze_opportunities(
        self,
        opportunities: List[Opportunity],
        profile: CompanyProfile,
    ) -> List[ScoredOpportunity]:
        """Analyze multiple opportunities.

        Args:
            opportunities: List of opportunities
            profile: Company profile

        Returns:
            List of scored opportunities, sorted by score descending
        """
        scored_opps = [
            self.analyze_opportunity(opp, profile) for opp in opportunities
        ]

        # Sort by score descending
        scored_opps.sort(reverse=True)

        return scored_opps

    def _identify_matches(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
        score: OpportunityScore,
    ) -> List[str]:
        """Identify why the opportunity matches the profile."""
        matches = []

        tech_details = score.technical_fit_details
        strategic_details = score.strategic_value_details

        # NAICS match
        if tech_details.get("naics_match") == "exact":
            matches.append(
                f"Perfect NAICS code match: {opportunity.naics_code}"
            )
        elif tech_details.get("naics_match") == "sector":
            matches.append(
                f"Same NAICS sector: {opportunity.naics_code}"
            )

        # Keywords
        matched_keywords = tech_details.get("matched_keywords", [])
        if matched_keywords:
            matches.append(
                f"Keyword matches: {', '.join(matched_keywords[:5])}"
                + (f" (+{len(matched_keywords) - 5} more)" if len(matched_keywords) > 5 else "")
            )

        # Capabilities
        matched_caps = tech_details.get("matched_capabilities", [])
        if matched_caps:
            matches.append(
                f"Capability matches: {', '.join(matched_caps[:5])}"
                + (f" (+{len(matched_caps) - 5} more)" if len(matched_caps) > 5 else "")
            )

        # Set-aside
        if tech_details.get("setaside_match") is True:
            matches.append(
                f"Eligible set-aside: {opportunity.set_aside}"
            )

        # Contract value
        if tech_details.get("value_match") == "in_range":
            matches.append(
                f"Contract value in preferred range: ${opportunity.contract_value:,.0f}"
            )

        # Agency
        if strategic_details.get("agency_match") is True:
            matches.append(f"Preferred agency: {opportunity.agency}")

        # Past performance
        pp_matches = score.pursuit_feasibility_details.get("past_performance_match", [])
        if isinstance(pp_matches, list) and pp_matches:
            matches.append(
                f"Relevant past performance in: {', '.join(pp_matches)}"
            )

        return matches

    def _identify_gaps(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
        score: OpportunityScore,
    ) -> List[str]:
        """Identify capability or eligibility gaps."""
        gaps = []

        tech_details = score.technical_fit_details
        strategic_details = score.strategic_value_details
        feasibility_details = score.pursuit_feasibility_details

        # NAICS mismatch
        if tech_details.get("naics_match") == "none":
            gaps.append(
                f"NAICS code mismatch: Opportunity requires {opportunity.naics_code}"
            )

        # Set-aside not eligible
        if tech_details.get("setaside_match") is False:
            gaps.append(
                f"Not eligible for set-aside: {opportunity.set_aside}"
            )

        # Keywords not matching well
        keyword_score = tech_details.get("keyword_score", 0)
        if keyword_score < 10 and profile.keywords:
            gaps.append("Limited keyword matches in description")

        # Agency not preferred
        if strategic_details.get("agency_match") is False:
            gaps.append(f"Agency not in preferred list: {opportunity.agency}")

        # Timeline issues
        if feasibility_details.get("timeline") in ["tight", "insufficient"]:
            days = feasibility_details.get("days_remaining", 0)
            gaps.append(
                f"Limited time to respond: {days} days until deadline"
            )

        # Past performance gaps
        pp_matches = feasibility_details.get("past_performance_match", [])
        if isinstance(pp_matches, list) and not pp_matches and profile.past_performance_domains:
            gaps.append("No clear past performance match")

        return gaps

    def _identify_red_flags(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
        score: OpportunityScore,
    ) -> List[str]:
        """Identify potential red flags."""
        red_flags = []

        feasibility_details = score.pursuit_feasibility_details
        tech_details = score.technical_fit_details

        # Timeline red flags
        if feasibility_details.get("timeline") == "insufficient":
            days = feasibility_details.get("days_remaining", 0)
            red_flags.append(
                f"⚠️ URGENT: Only {days} days to respond - may be insufficient"
            )

        # Contract value concerns
        if tech_details.get("value_match") == "too_large":
            red_flags.append(
                f"Contract value (${opportunity.contract_value:,.0f}) "
                "exceeds preferred maximum - resource risk"
            )

        # Incumbent advantage
        if opportunity.incumbent:
            red_flags.append(
                f"Incumbent contractor present: {opportunity.incumbent}"
            )

        # Set-aside ineligibility
        if tech_details.get("setaside_match") is False:
            red_flags.append(
                f"Cannot compete - ineligible for {opportunity.set_aside} set-aside"
            )

        # Low technical fit
        if score.technical_fit_score < 30:
            red_flags.append(
                "Low technical fit - significant capability gaps"
            )

        return red_flags

    def _generate_action_items(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
        score: OpportunityScore,
    ) -> List[str]:
        """Generate recommended next steps."""
        action_items = []

        category = score.category

        if category == OpportunityCategory.PRIME_TARGET:
            action_items.extend([
                "✓ Assign capture manager immediately",
                "✓ Review full solicitation document",
                "✓ Identify technical team and subject matter experts",
                "✓ Begin compliance matrix development",
                "✓ Schedule internal kick-off meeting",
            ])
            if opportunity.response_deadline:
                action_items.append(
                    f"✓ Calendar response deadline: {opportunity.response_deadline}"
                )

        elif category == OpportunityCategory.STRONG_CANDIDATE:
            action_items.extend([
                "Review detailed requirements in solicitation",
                "Assess resource availability for pursuit",
                "Evaluate need for teaming partners",
                "Conduct preliminary win probability analysis",
            ])
            if opportunity.response_deadline:
                action_items.append(
                    f"Calendar response deadline: {opportunity.response_deadline}"
                )

        elif category == OpportunityCategory.TEAMING_OPPORTUNITY:
            action_items.extend([
                "Identify potential teaming partners for capability gaps",
                "Reach out to partners with complementary capabilities",
                "Review requirements to determine prime vs. sub role",
                "Evaluate strategic value of pursuing as sub",
            ])

        elif category == OpportunityCategory.WATCH:
            action_items.extend([
                "Monitor for amendments or changes",
                "Add to watch list for future reference",
                "Consider if capabilities can be developed for similar future opportunities",
            ])

        else:  # PASS
            action_items.append("No action recommended - poor fit")

        # Add specific actions based on details
        tech_details = score.technical_fit_details

        # Missing certifications
        if score.pursuit_feasibility_details.get("certifications_held", 0) == 0:
            if category in [OpportunityCategory.PRIME_TARGET, OpportunityCategory.STRONG_CANDIDATE]:
                action_items.append("Verify certification requirements in solicitation")

        # Agency contact
        if opportunity.agency and category in [OpportunityCategory.PRIME_TARGET, OpportunityCategory.STRONG_CANDIDATE]:
            action_items.append(f"Contact {opportunity.agency} for clarifications if needed")

        return action_items

    def _generate_teaming_suggestions(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
        score: OpportunityScore,
        gaps: List[str],
    ) -> List[str]:
        """Generate teaming partner suggestions based on gaps."""
        suggestions = []

        if not profile.open_to_teaming:
            return suggestions

        tech_details = score.technical_fit_details

        # NAICS gap
        if tech_details.get("naics_match") == "none" and opportunity.naics_code:
            suggestions.append(
                f"Seek partners with NAICS {opportunity.naics_code} as primary"
            )

        # Set-aside gap
        if tech_details.get("setaside_match") is False and opportunity.set_aside:
            suggestions.append(
                f"Partner with {opportunity.set_aside}-certified company to gain eligibility"
            )

        # Keyword/capability gaps
        keyword_score = tech_details.get("keyword_score", 0)
        if keyword_score < 15:
            suggestions.append(
                "Seek partners with strong domain expertise in requirements area"
            )

        # Past performance gaps
        pp_matches = score.pursuit_feasibility_details.get("past_performance_match", [])
        if isinstance(pp_matches, list) and not pp_matches:
            suggestions.append(
                "Partner with company having relevant past performance"
            )

        # Agency experience
        if score.strategic_value_details.get("agency_match") is False and opportunity.agency:
            suggestions.append(
                f"Consider partner with {opportunity.agency} experience"
            )

        return suggestions
