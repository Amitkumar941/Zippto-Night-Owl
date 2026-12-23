# AI Usage and Judgment Report

## 1. AI Tools Used

- ChatGPT: Code assistance, debugging, statistical guidance
  and business interpretation.
- OpenRouter API: Natural-language business question answering.

## 2. AI Suggestions and Human Validation

### Case 1: City Standardization

Initial AI suggestion:
Replace inconsistent city names using a dictionary.

Issue:
The initial cleaning produced six unique cities instead of four.

Correction:
Applied string trimming and lowercase normalization
before mapping city names.

Validated result:
102,007 city names corrected and four unique cities retained.

### Case 2: Duplicate Removal

Initial AI suggestion:
Remove 1,133 exact duplicate records.

Issue:
Logical duplicates remained because the same orders were
recorded through different source systems and timestamps.

Correction:
Converted timestamps to IST, verified business columns
and removed duplicate order IDs.

Validated result:
3,691 total duplicate records removed.

### Case 3: Refund Reconciliation

Initial approach:
Match refund records to delivered orders using order IDs.

Issue:
All 10,086 refund rows failed to match because refund IDs
contained an additional "-R" suffix.

Correction:
Normalized refund IDs and removed duplicate refund records.

Validated result:
10,005 unique refund records, zero unmatched refunds
and zero financial reconciliation difference.

### Case 4: Business Interpretation

The free-delivery experiment increased night orders
by 14.85%.

However, demand growth alone was insufficient to establish
financial success.

Further analysis showed an estimated incremental night
contribution loss of ₹2.63 lakh.

Decision:
Reject unconditional free-delivery expansion based solely
on demand growth.

## 3. AI Assistant Validation

The dashboard's AI assistant receives verified SQL results
rather than calculating metrics directly from raw data.

An example profitability question was tested against
the SQL result identifying Hyderabad as the worst city
by night contribution margin per order (-₹52.14).

## 4. Limitations

- AI-generated answers may still contain errors.
- The assistant is limited to existing SQL analysis.
- The forecast uses only eight historical weeks.
- Business recommendations depend on the supplied
  cost assumptions.

## 5. Responsible AI Usage

AI was used to support analytical work, not as a replacement
for data validation.

API credentials are stored separately from source code.
Numerical findings were checked against Python and SQL
outputs before being included in the final analysis.