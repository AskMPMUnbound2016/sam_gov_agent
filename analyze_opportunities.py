#!/usr/bin/env python3
"""
SAM.gov Opportunity Analyzer - Simple Standalone Tool

This script analyzes SAM.gov opportunities against your company criteria,
filters them, scores them, and outputs the best matches.

Usage:
    python analyze_opportunities.py                           # Use default files
    python analyze_opportunities.py -o opps.csv -c criteria.json  # Custom files
    python analyze_opportunities.py --help                    # Show help

Requirements:
    pip install -r requirements.txt
"""

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, date
from pathlib import Path
from typing import Optional


# ============================================================================
# CONFIGURATION - Edit these defaults or use command line arguments
# ============================================================================

DEFAULT_OPPORTUNITIES_FILE = "data/opportunities.csv"  # Your SAM.gov data file
DEFAULT_CRITERIA_FILE = "data/my_criteria.json"        # Your company criteria


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class Opportunity:
    """Represents a SAM.gov opportunity."""
    solicitation_number: str
    title: str
    agency: str = ""
    office: str = ""
    posted_date: Optional[date] = None
    response_deadline: Optional[date] = None
    naics_code: str = ""
    set_aside: str = ""
    description: str = ""
    contract_value: Optional[float] = None
    contract_type: str = ""
    place_of_performance: str = ""

    def days_until_deadline(self) -> Optional[int]:
        """Calculate days until response deadline."""
        if self.response_deadline:
            return (self.response_deadline - date.today()).days
        return None


@dataclass
class Criteria:
    """Company criteria for filtering and scoring opportunities."""
    company_name: str = "My Company"
    naics_codes: list = field(default_factory=list)
    keywords: list = field(default_factory=list)
    capabilities: list = field(default_factory=list)
    set_asides: list = field(default_factory=list)
    preferred_agencies: list = field(default_factory=list)
    geographic_preferences: list = field(default_factory=list)
    contract_value_min: float = 0
    contract_value_max: float = 100000000
    min_response_days: int = 14
    exclude_keywords: list = field(default_factory=list)

    @classmethod
    def from_json(cls, filepath: str) -> "Criteria":
        """Load criteria from JSON file."""
        with open(filepath, 'r') as f:
            data = json.load(f)

        # Handle contract_value_range as tuple or separate fields
        if "contract_value_range" in data:
            data["contract_value_min"] = data["contract_value_range"][0]
            data["contract_value_max"] = data["contract_value_range"][1]
            del data["contract_value_range"]

        # Filter to only known fields
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in known_fields}

        return cls(**filtered_data)


@dataclass
class ScoredOpportunity:
    """An opportunity with its score and analysis."""
    opportunity: Opportunity
    overall_score: float
    category: str
    naics_match: bool
    keyword_matches: list
    capability_matches: list
    set_aside_eligible: bool
    agency_preferred: bool
    location_match: bool
    value_in_range: bool
    has_enough_time: bool
    reasons: list = field(default_factory=list)

    def __lt__(self, other):
        return self.overall_score < other.overall_score


# ============================================================================
# DATA LOADING
# ============================================================================

def load_opportunities_csv(filepath: str) -> list[Opportunity]:
    """Load opportunities from a CSV file."""
    opportunities = []

    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                # Parse dates
                posted_date = None
                if row.get('posted_date'):
                    try:
                        posted_date = datetime.strptime(row['posted_date'], '%Y-%m-%d').date()
                    except ValueError:
                        pass

                response_deadline = None
                if row.get('response_deadline'):
                    try:
                        response_deadline = datetime.strptime(row['response_deadline'], '%Y-%m-%d').date()
                    except ValueError:
                        pass

                # Parse contract value
                contract_value = None
                if row.get('contract_value'):
                    try:
                        contract_value = float(row['contract_value'].replace(',', '').replace('$', ''))
                    except ValueError:
                        pass

                opp = Opportunity(
                    solicitation_number=row.get('solicitation_number', row.get('notice_id', '')),
                    title=row.get('title', ''),
                    agency=row.get('agency', row.get('department', '')),
                    office=row.get('office', ''),
                    posted_date=posted_date,
                    response_deadline=response_deadline,
                    naics_code=row.get('naics_code', row.get('naics', '')),
                    set_aside=row.get('set_aside', row.get('setaside', '')),
                    description=row.get('description', ''),
                    contract_value=contract_value,
                    contract_type=row.get('contract_type', ''),
                    place_of_performance=row.get('place_of_performance', row.get('location', '')),
                )
                opportunities.append(opp)
            except Exception as e:
                print(f"Warning: Skipping row due to error: {e}")

    return opportunities


def load_opportunities_json(filepath: str) -> list[Opportunity]:
    """Load opportunities from a JSON file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict):
        # Handle SAM.gov API response format
        if 'opportunitiesData' in data:
            data = data['opportunitiesData']
        elif 'opportunities' in data:
            data = data['opportunities']
        else:
            data = [data]

    opportunities = []
    for item in data:
        try:
            # Parse dates
            posted_date = None
            date_field = item.get('posted_date') or item.get('postedDate') or item.get('publishDate')
            if date_field:
                try:
                    if isinstance(date_field, str):
                        posted_date = datetime.strptime(date_field[:10], '%Y-%m-%d').date()
                except ValueError:
                    pass

            response_deadline = None
            deadline_field = item.get('response_deadline') or item.get('responseDeadline') or item.get('archiveDate')
            if deadline_field:
                try:
                    if isinstance(deadline_field, str):
                        response_deadline = datetime.strptime(deadline_field[:10], '%Y-%m-%d').date()
                except ValueError:
                    pass

            # Parse contract value
            contract_value = None
            value_field = item.get('contract_value') or item.get('award') or item.get('estimatedValue')
            if value_field:
                try:
                    if isinstance(value_field, (int, float)):
                        contract_value = float(value_field)
                    elif isinstance(value_field, str):
                        contract_value = float(value_field.replace(',', '').replace('$', ''))
                except ValueError:
                    pass

            opp = Opportunity(
                solicitation_number=item.get('solicitation_number') or item.get('noticeId') or item.get('solicitationNumber', ''),
                title=item.get('title', ''),
                agency=item.get('agency') or item.get('department') or item.get('departmentName', ''),
                office=item.get('office') or item.get('subtierAgency', ''),
                posted_date=posted_date,
                response_deadline=response_deadline,
                naics_code=str(item.get('naics_code') or item.get('naicsCode') or item.get('naics', '')),
                set_aside=item.get('set_aside') or item.get('setAside') or item.get('typeOfSetAside', ''),
                description=item.get('description', ''),
                contract_value=contract_value,
                contract_type=item.get('contract_type') or item.get('typeOfContract', ''),
                place_of_performance=item.get('place_of_performance') or item.get('placeOfPerformance') or item.get('location', ''),
            )
            opportunities.append(opp)
        except Exception as e:
            print(f"Warning: Skipping opportunity due to error: {e}")

    return opportunities


def load_opportunities(filepath: str) -> list[Opportunity]:
    """Load opportunities from CSV or JSON file."""
    path = Path(filepath)
    if path.suffix.lower() == '.csv':
        return load_opportunities_csv(filepath)
    elif path.suffix.lower() == '.json':
        return load_opportunities_json(filepath)
    else:
        raise ValueError(f"Unsupported file format: {path.suffix}. Use .csv or .json")


# ============================================================================
# FILTERING & SCORING
# ============================================================================

def matches_criteria(opp: Opportunity, criteria: Criteria) -> bool:
    """Check if opportunity passes basic filters (pre-scoring)."""
    text = f"{opp.title} {opp.description}".lower()

    # Check exclusion keywords
    for exclude in criteria.exclude_keywords:
        if exclude.lower() in text:
            return False

    # Check minimum response time (only filter if deadline is in the future but too soon)
    days = opp.days_until_deadline()
    if days is not None and 0 < days < criteria.min_response_days:
        return False

    return True


def score_opportunity(opp: Opportunity, criteria: Criteria) -> ScoredOpportunity:
    """Score an opportunity against criteria."""
    score = 0
    reasons = []
    text = f"{opp.title} {opp.description}".lower()

    # NAICS Code Match (30 points)
    naics_match = False
    if opp.naics_code:
        if opp.naics_code in criteria.naics_codes:
            naics_match = True
            score += 30
            reasons.append(f"Exact NAICS match: {opp.naics_code}")
        elif any(opp.naics_code[:2] == n[:2] for n in criteria.naics_codes):
            score += 15
            reasons.append(f"NAICS sector match: {opp.naics_code[:2]}xxxx")

    # Keyword Matches (25 points max)
    keyword_matches = [kw for kw in criteria.keywords if kw.lower() in text]
    if keyword_matches and criteria.keywords:
        keyword_score = min(25, 25 * len(keyword_matches) / len(criteria.keywords))
        score += keyword_score
        reasons.append(f"Keywords matched: {', '.join(keyword_matches[:5])}")

    # Capability Matches (15 points max)
    capability_matches = [cap for cap in criteria.capabilities if cap.lower() in text]
    if capability_matches and criteria.capabilities:
        cap_score = min(15, 15 * len(capability_matches) / len(criteria.capabilities))
        score += cap_score
        reasons.append(f"Capabilities matched: {', '.join(capability_matches[:5])}")

    # Set-Aside Eligibility (15 points)
    set_aside_eligible = False
    if not opp.set_aside or opp.set_aside.lower() in ['', 'none', 'full and open']:
        set_aside_eligible = True
        score += 7.5  # Open competition
        reasons.append("Open competition")
    elif any(sa.lower() in opp.set_aside.lower() for sa in criteria.set_asides):
        set_aside_eligible = True
        score += 15
        reasons.append(f"Set-aside eligible: {opp.set_aside}")

    # Preferred Agency (10 points)
    agency_preferred = False
    if opp.agency and any(ag.lower() in opp.agency.lower() for ag in criteria.preferred_agencies):
        agency_preferred = True
        score += 10
        reasons.append(f"Preferred agency: {opp.agency}")

    # Geographic Match (5 points)
    location_match = False
    if opp.place_of_performance:
        if any(loc.lower() in opp.place_of_performance.lower() for loc in criteria.geographic_preferences):
            location_match = True
            score += 5
            reasons.append(f"Location match: {opp.place_of_performance}")
        elif 'remote' in opp.place_of_performance.lower() and 'remote' in [g.lower() for g in criteria.geographic_preferences]:
            location_match = True
            score += 5
            reasons.append("Remote work available")

    # Contract Value (bonus points, not required)
    value_in_range = True
    if opp.contract_value:
        if criteria.contract_value_min <= opp.contract_value <= criteria.contract_value_max:
            value_in_range = True
            reasons.append(f"Contract value in range: ${opp.contract_value:,.0f}")
        elif opp.contract_value < criteria.contract_value_min:
            value_in_range = False
            reasons.append(f"Contract value below minimum: ${opp.contract_value:,.0f}")
        else:
            value_in_range = False
            reasons.append(f"Contract value above maximum: ${opp.contract_value:,.0f}")

    # Response Time
    has_enough_time = True
    days = opp.days_until_deadline()
    if days is not None:
        if days >= criteria.min_response_days * 2:
            reasons.append(f"Plenty of time: {days} days remaining")
        elif days >= criteria.min_response_days:
            reasons.append(f"Adequate time: {days} days remaining")
        else:
            has_enough_time = False
            reasons.append(f"Tight timeline: {days} days remaining")

    # Determine category
    if score >= 80:
        category = "PRIME TARGET"
    elif score >= 60:
        category = "STRONG CANDIDATE"
    elif score >= 40:
        category = "TEAMING OPPORTUNITY"
    elif score >= 20:
        category = "WATCH"
    else:
        category = "PASS"

    return ScoredOpportunity(
        opportunity=opp,
        overall_score=score,
        category=category,
        naics_match=naics_match,
        keyword_matches=keyword_matches,
        capability_matches=capability_matches,
        set_aside_eligible=set_aside_eligible,
        agency_preferred=agency_preferred,
        location_match=location_match,
        value_in_range=value_in_range,
        has_enough_time=has_enough_time,
        reasons=reasons,
    )


def analyze_opportunities(
    opportunities: list[Opportunity],
    criteria: Criteria,
    filter_first: bool = True
) -> list[ScoredOpportunity]:
    """Analyze all opportunities against criteria."""
    scored = []

    for opp in opportunities:
        # Apply pre-filters
        if filter_first and not matches_criteria(opp, criteria):
            continue

        # Score the opportunity
        scored_opp = score_opportunity(opp, criteria)
        scored.append(scored_opp)

    # Sort by score (highest first)
    scored.sort(reverse=True)

    return scored


# ============================================================================
# OUTPUT
# ============================================================================

def print_results(
    scored_opps: list[ScoredOpportunity],
    criteria: Criteria,
    top_n: int = 20,
    show_all: bool = False,
    min_score: float = 0
):
    """Print analysis results to console."""
    print("\n" + "=" * 80)
    print(f"  SAM.gov Opportunity Analysis for: {criteria.company_name}")
    print("=" * 80)

    # Filter by minimum score
    filtered = [s for s in scored_opps if s.overall_score >= min_score]

    if not filtered:
        print("\nNo opportunities found matching your criteria.")
        return

    # Summary
    categories = {}
    for s in filtered:
        categories[s.category] = categories.get(s.category, 0) + 1

    print(f"\nTotal Opportunities Analyzed: {len(scored_opps)}")
    print(f"Matching Minimum Score ({min_score}): {len(filtered)}")
    print("\nBy Category:")
    for cat in ["PRIME TARGET", "STRONG CANDIDATE", "TEAMING OPPORTUNITY", "WATCH", "PASS"]:
        if cat in categories:
            print(f"  {cat}: {categories[cat]}")

    # Display top opportunities
    display_list = filtered if show_all else filtered[:top_n]

    print(f"\n{'=' * 80}")
    print(f"  TOP {len(display_list)} OPPORTUNITIES")
    print("=" * 80)

    for i, scored in enumerate(display_list, 1):
        opp = scored.opportunity

        # Category color/indicator
        cat_indicators = {
            "PRIME TARGET": "***",
            "STRONG CANDIDATE": "** ",
            "TEAMING OPPORTUNITY": "*  ",
            "WATCH": "   ",
            "PASS": "   ",
        }
        indicator = cat_indicators.get(scored.category, "   ")

        print(f"\n{indicator} #{i} | Score: {scored.overall_score:.1f} | {scored.category}")
        print("-" * 76)
        print(f"  Solicitation: {opp.solicitation_number}")
        print(f"  Title: {opp.title}")
        print(f"  Agency: {opp.agency}")

        if opp.naics_code:
            print(f"  NAICS: {opp.naics_code}")
        if opp.set_aside:
            print(f"  Set-Aside: {opp.set_aside}")
        if opp.contract_value:
            print(f"  Est. Value: ${opp.contract_value:,.0f}")
        if opp.place_of_performance:
            print(f"  Location: {opp.place_of_performance}")

        days = opp.days_until_deadline()
        if opp.response_deadline:
            days_str = f"({days} days)" if days else ""
            print(f"  Deadline: {opp.response_deadline} {days_str}")

        if scored.reasons:
            print(f"  Why: {'; '.join(scored.reasons[:4])}")

    print("\n" + "=" * 80)


def save_results_json(scored_opps: list[ScoredOpportunity], filepath: str):
    """Save results to JSON file."""
    results = []
    for scored in scored_opps:
        opp = scored.opportunity
        results.append({
            "rank": len(results) + 1,
            "score": scored.overall_score,
            "category": scored.category,
            "solicitation_number": opp.solicitation_number,
            "title": opp.title,
            "agency": opp.agency,
            "naics_code": opp.naics_code,
            "set_aside": opp.set_aside,
            "contract_value": opp.contract_value,
            "response_deadline": str(opp.response_deadline) if opp.response_deadline else None,
            "place_of_performance": opp.place_of_performance,
            "description": opp.description[:500] if opp.description else "",
            "reasons": scored.reasons,
            "naics_match": scored.naics_match,
            "keyword_matches": scored.keyword_matches,
            "set_aside_eligible": scored.set_aside_eligible,
            "agency_preferred": scored.agency_preferred,
        })

    with open(filepath, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: {filepath}")


def save_results_csv(scored_opps: list[ScoredOpportunity], filepath: str):
    """Save results to CSV file."""
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Rank', 'Score', 'Category', 'Solicitation', 'Title', 'Agency',
            'NAICS', 'Set-Aside', 'Contract Value', 'Deadline', 'Location', 'Reasons'
        ])

        for i, scored in enumerate(scored_opps, 1):
            opp = scored.opportunity
            writer.writerow([
                i,
                f"{scored.overall_score:.1f}",
                scored.category,
                opp.solicitation_number,
                opp.title,
                opp.agency,
                opp.naics_code,
                opp.set_aside,
                opp.contract_value or '',
                str(opp.response_deadline) if opp.response_deadline else '',
                opp.place_of_performance,
                '; '.join(scored.reasons[:3])
            ])

    print(f"Results saved to: {filepath}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Analyze SAM.gov opportunities against your company criteria",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python analyze_opportunities.py
  python analyze_opportunities.py -o data/opportunities.csv -c data/my_criteria.json
  python analyze_opportunities.py -o opps.json -c criteria.json --top 20 --min-score 40
  python analyze_opportunities.py --output results.json --output-csv results.csv
        """
    )

    parser.add_argument(
        '-o', '--opportunities',
        default=DEFAULT_OPPORTUNITIES_FILE,
        help=f'Path to opportunities file (CSV or JSON). Default: {DEFAULT_OPPORTUNITIES_FILE}'
    )
    parser.add_argument(
        '-c', '--criteria',
        default=DEFAULT_CRITERIA_FILE,
        help=f'Path to criteria JSON file. Default: {DEFAULT_CRITERIA_FILE}'
    )
    parser.add_argument(
        '-n', '--top',
        type=int,
        default=20,
        help='Number of top opportunities to display. Default: 20'
    )
    parser.add_argument(
        '--min-score',
        type=float,
        default=0,
        help='Minimum score to include in results. Default: 0'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Show all opportunities (not just top N)'
    )
    parser.add_argument(
        '--no-filter',
        action='store_true',
        help='Disable pre-filtering (include opportunities with tight deadlines, exclusion keywords)'
    )
    parser.add_argument(
        '--output',
        help='Save results to JSON file'
    )
    parser.add_argument(
        '--output-csv',
        help='Save results to CSV file'
    )

    args = parser.parse_args()

    # Check if files exist
    if not Path(args.opportunities).exists():
        print(f"Error: Opportunities file not found: {args.opportunities}")
        print(f"\nPlease provide a SAM.gov opportunities file (CSV or JSON).")
        print(f"You can download data from sam.gov or use the example file in data/")
        sys.exit(1)

    if not Path(args.criteria).exists():
        print(f"Error: Criteria file not found: {args.criteria}")
        print(f"\nPlease create a criteria JSON file. See data/my_criteria.json for template.")
        print(f"Or use: python analyze_opportunities.py -c data/example_company_profile.json")
        sys.exit(1)

    # Load data
    print(f"Loading opportunities from: {args.opportunities}")
    opportunities = load_opportunities(args.opportunities)
    print(f"Loaded {len(opportunities)} opportunities")

    print(f"Loading criteria from: {args.criteria}")
    criteria = Criteria.from_json(args.criteria)
    print(f"Company: {criteria.company_name}")

    # Analyze
    print(f"\nAnalyzing opportunities...")
    scored = analyze_opportunities(
        opportunities,
        criteria,
        filter_first=not args.no_filter
    )

    # Display results
    print_results(
        scored,
        criteria,
        top_n=args.top,
        show_all=args.all,
        min_score=args.min_score
    )

    # Save results if requested
    if args.output:
        save_results_json(scored, args.output)
    if args.output_csv:
        save_results_csv(scored, args.output_csv)


if __name__ == "__main__":
    main()
