"""Main scoring engine for opportunities."""

from typing import Dict, Any, List, Tuple
from datetime import date

from ..models import CompanyProfile, Opportunity, OpportunityScore, OpportunityCategory


class OpportunityScorer:
    """Scores opportunities against company profile."""

    def __init__(
        self,
        technical_weight: float = 0.50,
        strategic_weight: float = 0.30,
        feasibility_weight: float = 0.20,
    ):
        """Initialize scorer with custom weights.

        Args:
            technical_weight: Weight for technical fit score (default 50%)
            strategic_weight: Weight for strategic value score (default 30%)
            feasibility_weight: Weight for pursuit feasibility score (default 20%)
        """
        # Normalize weights to sum to 1
        total = technical_weight + strategic_weight + feasibility_weight
        self.technical_weight = technical_weight / total
        self.strategic_weight = strategic_weight / total
        self.feasibility_weight = feasibility_weight / total

    def score_opportunity(
        self,
        opportunity: Opportunity,
        profile: CompanyProfile,
    ) -> OpportunityScore:
        """Calculate comprehensive score for an opportunity.

        Args:
            opportunity: The opportunity to score
            profile: Company profile to score against

        Returns:
            OpportunityScore with detailed breakdown
        """
        # Calculate component scores
        tech_score, tech_details = self._calculate_technical_fit(opportunity, profile)
        strategic_score, strategic_details = self._calculate_strategic_value(
            opportunity, profile
        )
        feasibility_score, feasibility_details = self._calculate_pursuit_feasibility(
            opportunity, profile
        )

        # Calculate weighted overall score
        overall_score = (
            tech_score * self.technical_weight
            + strategic_score * self.strategic_weight
            + feasibility_score * self.feasibility_weight
        )

        # Determine category
        category = OpportunityScore.calculate_category(overall_score)

        return OpportunityScore(
            technical_fit_score=tech_score,
            strategic_value_score=strategic_score,
            pursuit_feasibility_score=feasibility_score,
            overall_score=overall_score,
            category=category,
            technical_fit_details=tech_details,
            strategic_value_details=strategic_details,
            pursuit_feasibility_details=feasibility_details,
        )

    def _calculate_technical_fit(
        self, opportunity: Opportunity, profile: CompanyProfile
    ) -> Tuple[float, Dict[str, Any]]:
        """Calculate technical fit score (0-100).

        Components:
        - NAICS code match (30 points)
        - Keywords match (25 points)
        - Capabilities match (20 points)
        - Set-aside eligibility (15 points)
        - Contract value within range (10 points)
        """
        score = 0.0
        details = {}

        # NAICS code match (30 points)
        naics_score = 0.0
        if opportunity.naics_code and profile.naics_codes:
            # Check for exact match
            if opportunity.naics_code in profile.naics_codes:
                naics_score = 30.0
                details["naics_match"] = "exact"
            # Check for same 2-digit sector
            elif any(
                opportunity.naics_code[:2] == code[:2] for code in profile.naics_codes
            ):
                naics_score = 15.0
                details["naics_match"] = "sector"
            else:
                details["naics_match"] = "none"
        score += naics_score
        details["naics_score"] = naics_score

        # Keywords match (25 points)
        keyword_score = 0.0
        matched_keywords = []
        if profile.keywords:
            text = f"{opportunity.title} {opportunity.description}".lower()
            for keyword in profile.keywords:
                if keyword.lower() in text:
                    matched_keywords.append(keyword)

            # Score based on percentage of keywords matched
            if matched_keywords:
                keyword_score = 25.0 * (len(matched_keywords) / len(profile.keywords))
                keyword_score = min(keyword_score, 25.0)

        score += keyword_score
        details["keyword_score"] = keyword_score
        details["matched_keywords"] = matched_keywords

        # Capabilities match (20 points)
        capability_score = 0.0
        matched_capabilities = []
        if profile.capabilities:
            text = f"{opportunity.title} {opportunity.description}".lower()
            for capability in profile.capabilities:
                if capability.lower() in text:
                    matched_capabilities.append(capability)

            if matched_capabilities:
                capability_score = 20.0 * (
                    len(matched_capabilities) / len(profile.capabilities)
                )
                capability_score = min(capability_score, 20.0)

        score += capability_score
        details["capability_score"] = capability_score
        details["matched_capabilities"] = matched_capabilities

        # Set-aside eligibility (15 points)
        setaside_score = 0.0
        if opportunity.set_aside:
            if opportunity.set_aside.upper() in [s.upper() for s in profile.set_asides]:
                setaside_score = 15.0
                details["setaside_match"] = True
            else:
                details["setaside_match"] = False
                details["setaside_note"] = f"Requires {opportunity.set_aside}"
        else:
            # No set-aside means open competition - neutral
            setaside_score = 7.5
            details["setaside_match"] = "unrestricted"

        score += setaside_score
        details["setaside_score"] = setaside_score

        # Contract value within range (10 points)
        value_score = 0.0
        if opportunity.contract_value:
            min_val, max_val = profile.contract_value_range
            if min_val <= opportunity.contract_value <= max_val:
                value_score = 10.0
                details["value_match"] = "in_range"
            elif opportunity.contract_value < min_val:
                # Too small - partial credit
                value_score = 3.0
                details["value_match"] = "too_small"
            else:
                # Too large - might still be worth pursuing
                value_score = 5.0
                details["value_match"] = "too_large"
        else:
            # No value specified - give partial credit
            value_score = 5.0
            details["value_match"] = "unspecified"

        score += value_score
        details["value_score"] = value_score

        return min(score, 100.0), details

    def _calculate_strategic_value(
        self, opportunity: Opportunity, profile: CompanyProfile
    ) -> Tuple[float, Dict[str, Any]]:
        """Calculate strategic value score (0-100).

        Components:
        - Preferred agency match (40 points)
        - Contract vehicle compatibility (25 points)
        - Geographic location preference (20 points)
        - Teaming opportunity potential (15 points)
        """
        score = 0.0
        details = {}

        # Preferred agency match (40 points)
        agency_score = 0.0
        if opportunity.agency and profile.preferred_agencies:
            # Check for exact match
            if any(
                agency.lower() in opportunity.agency.lower()
                for agency in profile.preferred_agencies
            ):
                agency_score = 40.0
                details["agency_match"] = True
            else:
                details["agency_match"] = False
        elif not profile.preferred_agencies:
            # No preference - neutral score
            agency_score = 20.0
            details["agency_match"] = "no_preference"

        score += agency_score
        details["agency_score"] = agency_score

        # Contract vehicle compatibility (25 points)
        vehicle_score = 0.0
        if opportunity.contract_vehicle and profile.contract_vehicles:
            if any(
                vehicle.lower() in opportunity.contract_vehicle.lower()
                for vehicle in profile.contract_vehicles
            ):
                vehicle_score = 25.0
                details["vehicle_match"] = True
            else:
                details["vehicle_match"] = False
        elif not opportunity.contract_vehicle:
            # No vehicle specified - neutral
            vehicle_score = 12.5
            details["vehicle_match"] = "unspecified"

        score += vehicle_score
        details["vehicle_score"] = vehicle_score

        # Geographic location preference (20 points)
        geo_score = 0.0
        if opportunity.place_of_performance and profile.geographic_preferences:
            if any(
                geo.lower() in opportunity.place_of_performance.lower()
                for geo in profile.geographic_preferences
            ):
                geo_score = 20.0
                details["geo_match"] = True
            else:
                details["geo_match"] = False
        elif not profile.geographic_preferences:
            # No preference - neutral
            geo_score = 10.0
            details["geo_match"] = "no_preference"

        score += geo_score
        details["geo_score"] = geo_score

        # Teaming opportunity potential (15 points)
        # This is estimated based on gaps in technical fit
        teaming_score = 0.0
        if profile.open_to_teaming:
            # If we have some matches but not all, teaming potential
            # This is a heuristic - could be enhanced with more data
            teaming_score = 7.5  # Base score for being open to teaming
            details["teaming_potential"] = "open"
        else:
            details["teaming_potential"] = "not_preferred"

        score += teaming_score
        details["teaming_score"] = teaming_score

        return min(score, 100.0), details

    def _calculate_pursuit_feasibility(
        self, opportunity: Opportunity, profile: CompanyProfile
    ) -> Tuple[float, Dict[str, Any]]:
        """Calculate pursuit feasibility score (0-100).

        Components:
        - Response time adequate (40 points)
        - Past performance relevance (30 points)
        - Certification requirements met (30 points)
        """
        score = 0.0
        details = {}

        # Response time adequate (40 points)
        timeline_score = 0.0
        days_remaining = opportunity.days_until_deadline()
        if days_remaining is not None:
            if days_remaining >= profile.min_response_days * 2:
                # Plenty of time
                timeline_score = 40.0
                details["timeline"] = "excellent"
            elif days_remaining >= profile.min_response_days:
                # Adequate time
                timeline_score = 30.0
                details["timeline"] = "adequate"
            elif days_remaining >= profile.min_response_days * 0.5:
                # Tight but possible
                timeline_score = 15.0
                details["timeline"] = "tight"
            else:
                # Too short
                timeline_score = 0.0
                details["timeline"] = "insufficient"

            details["days_remaining"] = days_remaining
        else:
            # No deadline specified - assume adequate
            timeline_score = 20.0
            details["timeline"] = "unspecified"

        score += timeline_score
        details["timeline_score"] = timeline_score

        # Past performance relevance (30 points)
        pp_score = 0.0
        if profile.past_performance_domains:
            text = f"{opportunity.title} {opportunity.description}".lower()
            matched_domains = [
                domain
                for domain in profile.past_performance_domains
                if domain.lower() in text
            ]

            if matched_domains:
                pp_score = 30.0 * (len(matched_domains) / len(profile.past_performance_domains))
                pp_score = min(pp_score, 30.0)
                details["past_performance_match"] = matched_domains
            else:
                details["past_performance_match"] = []
        else:
            # No past performance specified - neutral
            pp_score = 15.0
            details["past_performance_match"] = "unspecified"

        score += pp_score
        details["pp_score"] = pp_score

        # Certification requirements met (30 points)
        cert_score = 0.0
        if profile.certifications:
            # This is a heuristic - in real data, would check actual requirements
            # Give credit for having certifications
            cert_score = 15.0
            details["certifications_held"] = len(profile.certifications)
        else:
            cert_score = 10.0
            details["certifications_held"] = 0

        score += cert_score
        details["cert_score"] = cert_score

        return min(score, 100.0), details
