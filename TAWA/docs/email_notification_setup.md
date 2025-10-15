# Email Notification Setup for TAWA

## Overview

The TAWA orchestrator now automatically generates exception reports and sends email notifications to stakeholders upon completion of processing runs.

## Features

1. **Automatic Exception Report Generation**: Creates an Excel file (`Exception_Report_YYYYMMDD.xlsx`) containing:
   - Summary sheet with processing statistics
   - Exceptions sheet with detailed error information
   - Filters for HIGH severity errors, system errors, and authorization issues

2. **Email Notification via Outlook**: Sends the exception report as an email attachment using your Windows Outlook installation

3. **Configurable Recipients**: Easily configure recipients, CC, and sender account in `config/config.yml`

## Configuration

### Email Settings in config.yml

```yaml
# Email notification configuration
email:
  enabled: true  # Set to true to enable email notifications
  to_addrs: "Andrea.guo@hand-usa.com"  # Recipient email (can be list)
  cc_addrs: null  # CC recipients (optional)
  from_account: "Andrea.guo@hand-usa.com"  # Sender account for Outlook matching
```

### Configuration Options

- **enabled**: `true` or `false` - Controls whether emails are sent
- **to_addrs**: String or list of email addresses for primary recipients
  - Single: `"user@example.com"`
  - Multiple: `["user1@example.com", "user2@example.com"]`
- **cc_addrs**: Optional CC recipients (same format as to_addrs)
- **from_account**: Email address or domain to match your Outlook account
  - Can use partial match: `"hand-usa.com"` or `"Andrea.guo@hand-usa.com"`

## How It Works

1. **Processing Completion**: After all TO confirmations are processed, the system:
   - Reads the run log CSV file
   - Filters for exceptions and errors (HIGH severity, AUTH errors, etc.)
   - Generates an Excel report with two sheets:
     - **Summary**: Processing statistics and counts
     - **Exceptions**: Detailed exception records

2. **Report Location**: 
   - Saved to environment-specific reports directory
   - Default: `reports/ecq/Exception_Report_YYYYMMDD.xlsx`
   - For PROD: `reports/prd/Exception_Report_YYYYMMDD.xlsx`

3. **Email Sending**:
   - Connects to your Windows Outlook installation
   - Uses the configured sender account
   - Attaches the Excel report
   - Sends to configured recipients

## Prerequisites

- Windows OS with Outlook desktop application installed
- Outlook configured and logged in
- Python packages:
  - `pywin32` (for Outlook automation)
  - `pandas` (for Excel generation)
  - `openpyxl` (for Excel writing)

## Installation

Install required dependencies:

```bash
pip install pywin32 pandas openpyxl
```

## Usage

### Enable Email Notifications

Set `enabled: true` in `config/config.yml`:

```yaml
email:
  enabled: true
  to_addrs: "stakeholder@hand-usa.com"
  from_account: "Andrea.guo@hand-usa.com"
```

### Disable Email Notifications

Set `enabled: false` to generate reports without sending emails:

```yaml
email:
  enabled: false
```

The report will still be generated and saved to the reports directory.

### Multiple Recipients

Configure multiple recipients:

```yaml
email:
  enabled: true
  to_addrs: 
    - "manager@hand-usa.com"
    - "team@hand-usa.com"
  cc_addrs:
    - "supervisor@hand-usa.com"
  from_account: "Andrea.guo@hand-usa.com"
```

## Email Content

The automated email includes:

- **Subject**: `[TAWA] Exception Report - YYYY-MM-DD`
- **Body**: Processing summary including:
  - Total records processed
  - Records skipped
  - Environment (ECQ/PROD)
  - Dry run status
  - Report location
- **Attachment**: Exception_Report_YYYYMMDD.xlsx

## Exception Report Structure

### Summary Sheet
- Total Records Processed
- Total Exceptions
- Authorization Errors count
- System Errors count
- Other Errors count
- Report Generation timestamp

### Exceptions Sheet
All columns from run_log.csv for records with:
- Severity = "HIGH"
- Code contains "ERROR" or "EXCEPTION"
- Code = "AUTH_NOT_AUTHORIZED"

## Troubleshooting

### Email Not Sending

1. **Check Outlook**: Ensure Outlook is running and configured
2. **Check Configuration**: Verify `enabled: true` in config.yml
3. **Check Permissions**: Ensure Python has permission to access Outlook
4. **Check Logs**: Look for error messages in console output

### Wrong Sender Account

If the wrong Outlook account is used:
1. Update `from_account` in config.yml with correct email or domain
2. Use domain for fuzzy matching: `"hand-usa.com"`
3. Use full email for exact match: `"Andrea.guo@hand-usa.com"`

### Report Not Generated

1. Check if run_log.csv exists and is readable
2. Check reports directory permissions
3. Review console output for error messages

## Testing

To test email functionality without affecting production:

1. Set dry_run to true in config.yml
2. Run the orchestrator
3. Check that report is generated
4. Verify email is sent to test recipients

```bash
python src/orchestrator_legacy/main.py --dry-run true
```

## Advanced Usage

### Custom Report Directory

Specify custom report directory in config.yml:

```yaml
paths:
  reports_dir: "custom/reports/path"
```

### Environment-Specific Configuration

Reports are automatically saved to environment-specific directories:
- ECQ: `reports/ecq/`
- PRD: `reports/prd/`
- DEV: `reports/dev/`
- TEST: `reports/test/`

## Notes

- Email sending happens after all processing is complete
- If email fails, processing results are still saved
- Reports are always generated even if email is disabled
- The system uses Windows COM automation for Outlook integration
- Emails are sent directly without requiring user interaction






