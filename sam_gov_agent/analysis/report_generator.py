"""Report generator for opportunity analysis results."""

from typing import List, Dict, Any, Optional
from datetime import date, datetime
from collections import Counter

from ..models import ScoredOpportunity, OpportunityCategory


class ReportGenerator:
    """Generates formatted reports from analysis results."""

    def generate_markdown_report(
        self,
        scored_opportunities: List[ScoredOpportunity],
        company_name: str,
        top_n: int = 10,
        detail_n: int = 5,
    ) -> str:
        """Generate a comprehensive markdown report.

        Args:
            scored_opportunities: List of scored opportunities
            company_name: Company name for report header
            top_n: Number of top opportunities to include in summary
            detail_n: Number of opportunities to detail

        Returns:
            Markdown formatted report
        """
        if not scored_opportunities:
            return "# No opportunities found\n\nNo opportunities matched the search criteria."

        report_parts = []

        # Header
        report_parts.append(f"# SAM.gov Opportunity Analysis Report")
        report_parts.append(f"\n**Company:** {company_name}")
        report_parts.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_parts.append(f"**Total Opportunities Analyzed:** {len(scored_opportunities)}\n")

        # Executive Summary
        report_parts.append("## Executive Summary\n")
        report_parts.append(self._generate_summary_stats(scored_opportunities))

        # Top Opportunities Table
        report_parts.append(f"\n## Top {min(top_n, len(scored_opportunities))} Opportunities\n")
        report_parts.append(self._generate_opportunities_table(scored_opportunities[:top_n]))

        # Detailed Analysis for Top Opportunities
        report_parts.append(f"\n## Detailed Analysis - Top {min(detail_n, len(scored_opportunities))} Opportunities\n")
        for i, scored_opp in enumerate(scored_opportunities[:detail_n], 1):
            report_parts.append(f"\n### {i}. {scored_opp.opportunity.title}\n")
            report_parts.append(self._generate_detailed_analysis(scored_opp))

        # Teaming Opportunities Section
        teaming_opps = [
            opp for opp in scored_opportunities
            if opp.score.category == OpportunityCategory.TEAMING_OPPORTUNITY
        ]
        if teaming_opps:
            report_parts.append(f"\n## Teaming Opportunities ({len(teaming_opps)})\n")
            report_parts.append(
                "These opportunities are a good fit but have capability gaps. "
                "Consider pursuing as part of a team.\n"
            )
            report_parts.append(self._generate_opportunities_table(teaming_opps[:10]))

        # Watch List
        watch_opps = [
            opp for opp in scored_opportunities
            if opp.score.category == OpportunityCategory.WATCH
        ]
        if watch_opps:
            report_parts.append(f"\n## Watch List ({len(watch_opps)})\n")
            report_parts.append(
                "Monitor these opportunities for changes. Not immediate priorities.\n"
            )
            report_parts.append(self._generate_opportunities_table(watch_opps[:5]))

        # Weekly Metrics
        report_parts.append("\n## Weekly Metrics\n")
        report_parts.append(self._generate_weekly_metrics(scored_opportunities))

        return "\n".join(report_parts)

    def _generate_summary_stats(self, scored_opportunities: List[ScoredOpportunity]) -> str:
        """Generate summary statistics."""
        # Category counts
        category_counts = Counter(
            opp.score.category for opp in scored_opportunities
        )

        # Average score
        avg_score = sum(
            opp.score.overall_score for opp in scored_opportunities
        ) / len(scored_opportunities)

        lines = [
            f"- **Average Score:** {avg_score:.1f}/100",
            f"- **Prime Targets:** {category_counts.get(OpportunityCategory.PRIME_TARGET, 0)}",
            f"- **Strong Candidates:** {category_counts.get(OpportunityCategory.STRONG_CANDIDATE, 0)}",
            f"- **Teaming Opportunities:** {category_counts.get(OpportunityCategory.TEAMING_OPPORTUNITY, 0)}",
            f"- **Watch:** {category_counts.get(OpportunityCategory.WATCH, 0)}",
            f"- **Pass:** {category_counts.get(OpportunityCategory.PASS, 0)}",
        ]

        return "\n".join(lines)

    def _generate_opportunities_table(self, opportunities: List[ScoredOpportunity]) -> str:
        """Generate a table of opportunities."""
        if not opportunities:
            return "*No opportunities in this category*\n"

        lines = [
            "| Rank | Solicitation | Title | Agency | Deadline | Score | Category |",
            "|------|--------------|-------|--------|----------|-------|----------|",
        ]

        for i, scored_opp in enumerate(opportunities, 1):
            opp = scored_opp.opportunity
            score = scored_opp.score

            # Format deadline
            deadline_str = opp.response_deadline.strftime("%Y-%m-%d") if opp.response_deadline else "TBD"

            # Truncate title if too long
            title = opp.title[:50] + "..." if len(opp.title) > 50 else opp.title

            # Agency
            agency = opp.agency[:20] if opp.agency else "N/A"

            lines.append(
                f"| {i} | {opp.solicitation_number} | {title} | {agency} | "
                f"{deadline_str} | {score.overall_score:.1f} | {score.category.value} |"
            )

        return "\n".join(lines)

    def _generate_detailed_analysis(self, scored_opp: ScoredOpportunity) -> str:
        """Generate detailed analysis for a single opportunity."""
        opp = scored_opp.opportunity
        score = scored_opp.score

        lines = []

        # Opportunity Summary
        lines.append("#### Opportunity Summary")
        lines.append(f"- **Solicitation Number:** {opp.solicitation_number}")
        lines.append(f"- **Agency/Office:** {opp.agency or 'N/A'}" + (f" / {opp.office}" if opp.office else ""))
        lines.append(f"- **Posted Date:** {opp.posted_date.strftime('%Y-%m-%d') if opp.posted_date else 'N/A'}")
        lines.append(f"- **Response Deadline:** {opp.response_deadline.strftime('%Y-%m-%d') if opp.response_deadline else 'TBD'}")

        # Days until deadline
        days = opp.days_until_deadline()
        if days is not None:
            urgency = "🔴 URGENT" if days < 7 else "🟡 SOON" if days < 14 else "🟢"
            lines.append(f"- **Days Remaining:** {days} {urgency}")

        lines.append(f"- **Contract Value:** ${opp.contract_value:,.0f}" if opp.contract_value else "- **Contract Value:** Not specified")
        lines.append(f"- **Set-Aside:** {opp.set_aside or 'None / Open Competition'}")
        lines.append(f"- **NAICS Code:** {opp.naics_code or 'N/A'}")

        # Scores
        lines.append("\n#### Scores")
        lines.append(f"- **Overall Score:** {score.overall_score:.1f}/100 - **{score.category.value}**")
        lines.append(f"- **Technical Fit:** {score.technical_fit_score:.1f}/100")
        lines.append(f"- **Strategic Value:** {score.strategic_value_score:.1f}/100")
        lines.append(f"- **Pursuit Feasibility:** {score.pursuit_feasibility_score:.1f}/100")

        # Why It Matches
        if scored_opp.matches:
            lines.append("\n#### Why It Matches")
            for match in scored_opp.matches:
                lines.append(f"- ✓ {match}")

        # Gaps
        if scored_opp.gaps:
            lines.append("\n#### Gaps / Concerns")
            for gap in scored_opp.gaps:
                lines.append(f"- ⚠️ {gap}")

        # Red Flags
        if scored_opp.red_flags:
            lines.append("\n#### Red Flags")
            for flag in scored_opp.red_flags:
                lines.append(f"- {flag}")

        # Action Items
        if scored_opp.action_items:
            lines.append("\n#### Action Items")
            for action in scored_opp.action_items:
                lines.append(f"- {action}")

        # Teaming Suggestions
        if scored_opp.teaming_suggestions:
            lines.append("\n#### Teaming Partner Suggestions")
            for suggestion in scored_opp.teaming_suggestions:
                lines.append(f"- {suggestion}")

        return "\n".join(lines)

    def _generate_weekly_metrics(self, scored_opportunities: List[ScoredOpportunity]) -> str:
        """Generate weekly metrics summary."""
        total = len(scored_opportunities)

        targets = sum(
            1 for opp in scored_opportunities
            if opp.score.category == OpportunityCategory.PRIME_TARGET
        )

        strong = sum(
            1 for opp in scored_opportunities
            if opp.score.category == OpportunityCategory.STRONG_CANDIDATE
        )

        avg_score = sum(
            opp.score.overall_score for opp in scored_opportunities
        ) / total if total > 0 else 0

        # Upcoming deadlines (next 7 days)
        today = date.today()
        urgent = sum(
            1 for opp in scored_opportunities
            if opp.opportunity.days_until_deadline()
            and opp.opportunity.days_until_deadline() <= 7
        )

        lines = [
            f"- **Total Opportunities Scanned:** {total}",
            f"- **Prime Targets Found:** {targets}",
            f"- **Strong Candidates Found:** {strong}",
            f"- **Average Opportunity Score:** {avg_score:.1f}/100",
            f"- **Urgent (Deadline ≤ 7 days):** {urgent}",
        ]

        # Top agencies
        agency_counter = Counter(
            opp.opportunity.agency
            for opp in scored_opportunities
            if opp.opportunity.agency
        )
        if agency_counter:
            top_agencies = agency_counter.most_common(3)
            lines.append(f"- **Top Agencies:** {', '.join(f'{agency} ({count})' for agency, count in top_agencies)}")

        # Top NAICS codes
        naics_counter = Counter(
            opp.opportunity.naics_code
            for opp in scored_opportunities
            if opp.opportunity.naics_code
        )
        if naics_counter:
            top_naics = naics_counter.most_common(3)
            lines.append(f"- **Top NAICS Codes:** {', '.join(f'{naics} ({count})' for naics, count in top_naics)}")

        return "\n".join(lines)

    def generate_json_export(self, scored_opportunities: List[ScoredOpportunity]) -> List[Dict[str, Any]]:
        """Export scored opportunities as JSON-serializable list.

        Args:
            scored_opportunities: List of scored opportunities

        Returns:
            List of dictionaries ready for JSON export
        """
        return [
            {
                "opportunity": opp.opportunity.model_dump(mode='json'),
                "score": opp.score.model_dump(mode='json'),
                "matches": opp.matches,
                "gaps": opp.gaps,
                "red_flags": opp.red_flags,
                "action_items": opp.action_items,
                "teaming_suggestions": opp.teaming_suggestions,
            }
            for opp in scored_opportunities
        ]
