# SAM.gov Opportunity Scanner - Local RAG Agent

A local RAG-powered agent that analyzes SAM.gov contract opportunities and matches them against your company's capabilities to identify high-probability opportunities.

## Features

- **Smart Opportunity Scoring**: Multi-dimensional scoring (Technical Fit, Strategic Value, Pursuit Feasibility)
- **RAG-Powered Analysis**: Semantic search using vector embeddings for deep opportunity matching
- **Automated Categorization**: Classifies opportunities into actionable categories
- **Detailed Reports**: Generates comprehensive analysis with action items
- **Local Processing**: All analysis runs locally - no external API calls required

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### 1. Prepare Your Company Profile

Create a JSON file with your company's capabilities and preferences:

```json
{
  "company_name": "Tech Solutions Inc",
  "naics_codes": ["541512", "541519"],
  "keywords": ["software development", "cloud computing", "cybersecurity"],
  "set_asides": ["8(a)", "SDVOSB"],
  "preferred_agencies": ["DOD", "DHS"],
  "contract_value_range": [100000, 10000000],
  "capabilities": ["AWS", "Python", "Security Clearance"],
  "certifications": ["ISO 9001", "CMMI Level 3"]
}
```

### 2. Load SAM.gov Opportunities

Download opportunities from SAM.gov and save as CSV or JSON.

### 3. Run Analysis

```bash
python -m sam_gov_agent.cli analyze \
  --opportunities data/opportunities.csv \
  --profile data/company_profile.json \
  --output results/analysis_report.md
```

### 4. Review Results

The tool will generate a ranked list of opportunities with detailed analysis.

## Project Structure

```
sam_gov_agent/
├── sam_gov_agent/           # Main package
│   ├── models/             # Data models
│   ├── scoring/            # Scoring algorithms
│   ├── rag/                # RAG engine
│   ├── analysis/           # Analysis engine
│   └── cli.py              # Command-line interface
├── data/                   # Sample data
├── tests/                  # Unit tests
└── requirements.txt        # Dependencies
```

## Scoring Methodology

### Technical Fit Score (50% weight)
- NAICS code match
- Keywords match in title/description
- Required capabilities vs company capabilities
- Set-aside eligibility match
- Contract value within preferred range

### Strategic Value Score (30% weight)
- Preferred agency match
- Contract vehicle compatibility
- Geographic location preference
- Teaming opportunity potential

### Pursuit Feasibility Score (20% weight)
- Response time adequate
- Past performance relevance
- Resource availability likelihood
- Certification requirements met

### Overall Score Categories
- **PRIME TARGET** (80-100): Pursue immediately
- **STRONG CANDIDATE** (60-79): Review details, likely pursue
- **TEAMING OPPORTUNITY** (40-59): Good fit but gaps, seek partners
- **WATCH** (20-39): Monitor for changes, not priority
- **PASS** (0-19): Poor fit, ignore

## License

MIT
