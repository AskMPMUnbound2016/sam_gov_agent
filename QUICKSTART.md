# Quick Start Guide

Get started with SAM.gov Opportunity Scanner in 5 minutes!

## 1. Install

```bash
# Clone repository
git clone <repository-url>
cd sam_gov_agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## 2. Try the Example

Run the tool with included example data:

```bash
python -m sam_gov_agent.cli analyze \
  -o data/example_opportunities.csv \
  -p data/example_company_profile.json \
  --output results/example_report.md \
  --top-n 10
```

This will:
- Analyze 10 sample SAM.gov opportunities
- Score them against the example company profile
- Generate a detailed markdown report

## 3. View Results

Check the console output for a color-coded table of opportunities:

- 🟢 **GREEN** = Prime Target (80-100 score): Pursue immediately
- 🔵 **CYAN** = Strong Candidate (60-79 score): Likely pursue
- 🟡 **YELLOW** = Teaming Opportunity (40-59 score): Seek partners
- ⚪ **DIM** = Watch (20-39 score): Monitor
- 🔴 **RED** = Pass (0-19 score): Skip

Open `results/example_report.md` for detailed analysis.

## 4. Create Your Profile

Create your company profile:

```bash
python -m sam_gov_agent.cli create-profile -o data/my_company.json
```

Or copy and edit `data/example_company_profile.json`:

```json
{
  "company_name": "Your Company",
  "naics_codes": ["541512"],
  "keywords": ["your", "capabilities"],
  "set_asides": ["8(a)", "SDVOSB"],
  "preferred_agencies": ["DOD", "DHS"],
  "contract_value_range": [100000, 10000000]
}
```

## 5. Analyze Your Opportunities

### Get SAM.gov Data

1. Visit [SAM.gov Contract Opportunities](https://sam.gov/content/opportunities)
2. Search for opportunities
3. Export results as CSV

### Run Analysis

```bash
python -m sam_gov_agent.cli analyze \
  -o path/to/your/opportunities.csv \
  -p data/my_company.json \
  --output results/my_report.md
```

## Understanding Your Results

### Scoring Breakdown

**Overall Score = Technical Fit (50%) + Strategic Value (30%) + Feasibility (20%)**

**Technical Fit (50%)**
- ✓ NAICS code match
- ✓ Keywords in description
- ✓ Capabilities match
- ✓ Set-aside eligibility
- ✓ Contract value in range

**Strategic Value (30%)**
- ✓ Preferred agency
- ✓ Contract vehicle compatibility
- ✓ Geographic preference
- ✓ Teaming potential

**Feasibility (20%)**
- ✓ Time to respond
- ✓ Past performance relevance
- ✓ Certifications met

### What to Do Next

**Prime Targets (80-100)**
1. Assign capture manager
2. Review full solicitation
3. Assemble technical team
4. Calendar deadline
5. Begin compliance matrix

**Strong Candidates (60-79)**
1. Review requirements
2. Assess resources
3. Evaluate teaming needs
4. Conduct win probability analysis

**Teaming Opportunities (40-59)**
1. Identify partners for gaps
2. Reach out to potential teammates
3. Determine prime vs sub role

**Watch (20-39)**
- Monitor for changes
- Add to watch list

**Pass (0-19)**
- No action needed

## Tips

1. **Update keywords regularly** - Keep your profile current
2. **Act on prime targets immediately** - 80+ scores deserve attention
3. **Build teaming network** - Use suggestions to find partners
4. **Set realistic ranges** - Don't be too narrow with preferences
5. **Review gaps carefully** - They show where you need help

## Next Steps

- Read [USAGE.md](USAGE.md) for detailed documentation
- Customize scoring weights in `.env`
- Set up automated analysis with cron jobs
- Integrate with your CRM or opportunity tracking system

## Common Issues

**"Invalid NAICS code"** - Must be 6 digits, no hyphens

**Low scores everywhere** - Profile may be too restrictive, broaden keywords

**No Prime Targets** - Opportunity set may not match your profile well

## Need Help?

1. Check [USAGE.md](USAGE.md) for detailed guide
2. Review example files in `data/`
3. Run tests: `pytest tests/`

---

**Ready to find your next big opportunity? Start analyzing!** 🚀
