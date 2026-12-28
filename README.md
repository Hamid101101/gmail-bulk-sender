# Gmail Bulk Email Sender

Send personalized emails with attachments via Gmail using a JSON recipient file.

## Project structure

```
condidature-spontane-scripts/
├── send_emails.py      # Main script
├── .env                # Your Gmail credentials (create from .env.example)
├── .env.example        # Template for .env
├── recipients.json     # Recipient list in JSON format (edit this)
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

## 1. Install dependencies

```bash
pip install -r requirements.txt
```

## 2. Set up your Gmail credentials

Gmail blocks scripts from signing in with your normal password. You need an **App Password**:

1. Turn on **2-Step Verification** on your Google Account:  
   https://myaccount.google.com/signinoptions/two-step-verification
2. Create an App Password:  
   https://myaccount.google.com/apppasswords
   - App: **Mail**
   - Device: **Other** (or your computer)
   - Copy the 16-character password
3. Copy `.env.example` to `.env` and fill it in:

```bash
cp .env.example .env
```

Then edit `.env`:

```
GMAIL_USER=boukhrishamid17@gmail.com
GMAIL_APP_PASSWORD=abcd1234efgh5678
```

## 3. Edit your recipient list

Open `recipients.json`. Each entry needs `email`, `subject`, and `body`.  
`attachment` is optional — if omitted, the default from `--attachment` is used.

Example:

```json
[
  {
    "email": "recruiter1@company.com",
    "subject": "Candidature spontanée - Développeur",
    "body": "Bonjour,\n\nJe vous transmet ma candidature.\n\nCordialement,\nAbdelhamid",
    "attachment": "/path/to/CV_specific.pdf"
  },
  {
    "email": "recruiter2@company.com",
    "subject": "Candidature spontanée",
    "body": "Bonjour,\n\nJe suis intéressé par rejoindre votre équipe.\n\nCordialement,\nAbdelhamid"
    # no attachment -> uses default from --attachment
  }
]
```

## 4. Test with a dry run (no emails sent)

```bash
python3 send_emails.py recipients.json \
  --attachment /path/to/default_CV.pdf \
  --dry-run
```

This validates your JSON and shows what would be sent, without connecting to Gmail.

## 5. Send for real

```bash
python3 send_emails.py recipients.json \
  --attachment /path/to/default_CV.pdf
```

Because your credentials are in `.env`, you don't need to pass `--sender` or `--password`. The script reads them automatically.

## ⚠️ Tips

- Always run `--dry-run` first to check your JSON and attachments.
- Gmail may limit how many emails you can send per day (especially on free accounts). For large lists, send in batches.
- Never share your `.env` file — it contains your App Password.