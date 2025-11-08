# Usage Guide

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd sam_gov_agent
```

### 2. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Getting Started

### Step 1: Create Your Company Profile

You can create a company profile interactively or by editing a JSON file.

#### Interactive Creation

```bash
python -m sam_gov_agent.cli create-profile -o data/my_company.json
```

#### Manual Creation

Copy and edit `data/example_company_profile.json`:

```json
{
  "company_name": "Your Company Name",
  "naics_codes": ["541512"],
  "keywords": ["your", "capabilities"],
  "set_asides": ["8(a)", "SDVOSB"],
  "preferred_agencies": ["DOD", "DHS"],
  "contract_value_range": [100000, 10000000]
}
```

**Key Fields:**

- `naics_codes`: Your primary and secondary NAICS codes (6 digits)
- `keywords`: Capability keywords that describe your services
- `capabilities`: Specific technical capabilities
- `set_asides`: Set-aside certifications you hold
- `preferred_agencies`: Government agencies you prefer to work with
- `contract_value_range`: [minimum, maximum] contract values you can handle
- `min_response_days`: Minimum days needed to prepare a proposal

### Step 2: Prepare Opportunities Data

#### Option A: Download from SAM.gov

1. Visit [SAM.gov](https://sam.gov/content/opportunities)
2. Search for opportunities matching your criteria
3. Export results as CSV

#### Option B: Use Example Data

```bash
# Use the included example data
python -m sam_gov_agent.cli analyze \
  -o data/example_opportunities.csv \
  -p data/example_company_profile.json \
  --output results/example_report.md
```

### Step 3: Run Analysis

```bash
python -m sam_gov_agent.cli analyze \
  --opportunities data/opportunities.csv \
  --profile data/company_profile.json \
  --output results/analysis_report.md \
  --top-n 10
```

**Options:**

- `--opportunities`, `-o`: Path to opportunities CSV or JSON file (required)
- `--profile`, `-p`: Path to company profile JSON (required)
- `--output`, `-out`: Path for markdown report output (optional)
- `--json-output`, `-j`: Path for JSON export (optional)
- `--top-n`, `-n`: Number of top opportunities to display (default: 10)

## Understanding the Output

### Console Output

The tool displays a color-coded table with top opportunities:

- **Green** = PRIME TARGET (Score 80-100): Pursue immediately
- **Cyan** = STRONG CANDIDATE (Score 60-79): Review and likely pursue
- **Yellow** = TEAMING OPPORTUNITY (Score 40-59): Seek partners
- **Dim** = WATCH (Score 20-39): Monitor for changes
- **Red** = PASS (Score 0-19): Poor fit

### Markdown Report

The report includes:

1. **Executive Summary**: Overall statistics and category counts
2. **Top Opportunities Table**: Quick scan of highest-scored opportunities
3. **Detailed Analysis**: In-depth analysis of top 5-10 opportunities including:
   - Opportunity details (solicitation number, agency, deadline, etc.)
   - Scoring breakdown (Technical Fit, Strategic Value, Pursuit Feasibility)
   - Why it matches your capabilities
   - Gaps and concerns
   - Red flags
   - Action items
   - Teaming partner suggestions (if applicable)
4. **Teaming Opportunities**: Opportunities where partnering is recommended
5. **Watch List**: Lower-priority opportunities to monitor
6. **Weekly Metrics**: Summary statistics

### JSON Export

JSON format contains all scored opportunities with complete details, suitable for:
- Integration with other tools
- Custom reporting
- Database import
- Further analysis

## CSV Format for Opportunities

Your CSV should include these columns (all optional except `solicitation_number` and `title`):

```csv
solicitation_number,title,agency,office,posted_date,response_deadline,naics_code,set_aside,description,contract_value,contract_type,place_of_performance
```

**Field Formats:**

- `posted_date`, `response_deadline`: YYYY-MM-DD format
- `contract_value`: Numeric (e.g., 1000000 for $1M)
- `naics_code`: 6-digit code
- `set_aside`: 8(a), SDVOSB, WOSB, HUBZone, etc.

## Scoring Methodology

### Overall Score = Technical Fit (50%) + Strategic Value (30%) + Pursuit Feasibility (20%)

#### Technical Fit Score (0-100)
- **NAICS code match** (30 points): Exact match or same sector
- **Keywords match** (25 points): Your keywords found in title/description
- **Capabilities match** (20 points): Your capabilities mentioned
- **Set-aside eligibility** (15 points): Eligible for set-aside or open competition
- **Contract value in range** (10 points): Within your preferred range

#### Strategic Value Score (0-100)
- **Preferred agency** (40 points): Agency is on your preferred list
- **Contract vehicle** (25 points): Compatible with your vehicles
- **Geographic preference** (20 points): Location matches preferences
- **Teaming potential** (15 points): Good opportunity for teaming

#### Pursuit Feasibility Score (0-100)
- **Response time** (40 points): Adequate time before deadline
- **Past performance relevance** (30 points): Match with your past work
- **Certification requirements** (30 points): You meet requirements

## Tips for Best Results

1. **Be Specific with Keywords**: Include domain-specific terms, not just general capabilities
2. **Keep Profile Updated**: Regularly update your capabilities and past performance
3. **Set Realistic Value Ranges**: Don't set ranges too narrow or too broad
4. **Review Gaps Carefully**: Pay attention to gaps - they indicate where you need partners
5. **Act on Prime Targets**: Opportunities scoring 80+ deserve immediate attention
6. **Build Teaming Network**: Use teaming suggestions to identify potential partners
7. **Monitor Watch List**: Lower-scored opportunities may become relevant later

## Advanced Usage

### Using RAG for Semantic Search (Optional)

The tool includes RAG capabilities for semantic similarity search:

```bash
python -m sam_gov_agent.cli analyze \
  -o data/opportunities.csv \
  -p data/profile.json \
  --use-rag
```

This uses vector embeddings to find semantically similar opportunities, even if exact keywords don't match.

### Batch Processing

Process multiple opportunity sets:

```bash
for file in data/opportunities_*.csv; do
  python -m sam_gov_agent.cli analyze \
    -o "$file" \
    -p data/profile.json \
    --output "results/report_$(basename $file .csv).md"
done
```

### Custom Scoring Weights

Edit `.env` file to customize scoring weights:

```env
TECHNICAL_FIT_WEIGHT=50
STRATEGIC_VALUE_WEIGHT=30
PURSUIT_FEASIBILITY_WEIGHT=20
```

Weights must sum to 100.

## Troubleshooting

### Common Issues

**Error: "Invalid NAICS code"**
- NAICS codes must be exactly 6 digits
- Remove any hyphens or spaces

**Warning: "Failed to parse row"**
- Check CSV formatting
- Ensure dates are in YYYY-MM-DD format
- Verify numeric fields contain only numbers

**Low Scores Across All Opportunities**
- Profile may be too restrictive
- Keywords may not match opportunity language
- Try broadening keywords and NAICS codes

**No Prime Targets Found**
- Opportunity set may not match your profile
- Consider adjusting contract value range
- Review and expand keywords

## Integration with SAM.gov

### Automated Workflow

1. Set up scheduled SAM.gov API calls (if you have API access)
2. Export opportunities to CSV
3. Run analysis with cron job or scheduled task
4. Email or save reports to shared location

### Example Cron Job (Linux)

```bash
# Run analysis every Monday at 8 AM
0 8 * * 1 cd /path/to/sam_gov_agent && ./venv/bin/python -m sam_gov_agent.cli analyze -o data/weekly_opps.csv -p data/profile.json -out results/weekly_report_$(date +\%Y\%m\%d).md
```

## Support

For issues or questions:
1. Check this usage guide
2. Review README.md
3. Examine example data files
4. Check error messages for specific guidance
