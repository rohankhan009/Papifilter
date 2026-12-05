# 💰 Firebase Balance Monitor Bot - by @papiatma

Telegram bot to monitor bank balances from Firebase devices with advanced filtering and credit alerts.

## Features

✅ **Firebase Management**
- Add single Firebase (URL + Key)
- Bulk upload via TXT file (auto-extract URLs from messy text)
- Auto-extract Firebase keys/secrets

✅ **Balance Filter**
- **Min Balance Filter** - Custom threshold (1K, 5K, 10K, 25K, 50K, 1L or custom)
- **Device Filter** - All devices OR Online only
- **Bank Filter** - Show specific banks only
- Shows: Device ID + Balance + Bank + Phone

✅ **Credit Alerts**
- Auto-detect new credits
- Alert when credit >= threshold (e.g., 5K+)
- Message: Device ID + Amount + Bank + Balance
- Real-time monitoring (60 sec interval)

✅ **Bank Filter**
- Filter by bank names (HDFC, SBI, ICICI, etc.)
- Applies to balance + alerts
- One per line or comma-separated

✅ **Auto-Refresh**
- Checks for new online devices
- Monitors for new credits
- Sends Telegram message on new credit
- Toggle on/off

## Quick Start

### 1. Install Dependencies
```bash
cd balance_bot
pip install -r requirements.txt
```

### 2. Configure
Edit `bot.py` or set environment variables:
```python
BOT_TOKEN = "[REDACTED]
ADMIN_IDS = [9025860098]
```

Environment variables:
```bash
export BOT_TOKEN="[REDACTED]
export ADMIN_IDS="9025860098"
```

### 3. Run Bot
```bash
python bot.py
```

## Usage

### Add Firebase
1. Send `/start`
2. Tap **"🔥 Add Firebase"**
3. Send Firebase URL:
   ```
   https://your-app.firebaseio.com
   https://your-app-default-rtdb.firebaseio.com
   ```
4. Optionally send key in same message

### Bulk Upload TXT
1. Tap **"📄 Upload TXT"**
2. Send TXT file with Firebase URLs
3. Bot auto-extracts URLs + keys from messy text

**Supported formats:**
```
https://app1.firebaseio.com key123abc
app2-default-rtdb.firebaseio.com
Random text... https://app3.firebaseio.com secret456xyz
key: abc123def456
url: https://app4.firebaseio.com
```

### Balance Filter
1. Tap **"💰 Balance Filter"**
2. Adjust filters:
   - **Min Balance**: 1K, 5K, 10K, 25K, 50K, 1L or custom
   - **Device**: Online Only OR All Devices
   - **Bank**: Specific banks or all
3. Tap **"🔍 Check Balance Now"**
4. See results sorted by balance (highest first)

**Example Output:**
```
1. 🟢 ₹85,000.00 🟢
   🏦 HDFC BANK
   📱 device_123
   📞 9876543210

2. 🟢 ₹42,500.00 ⚫
   🏦 SBI
   📱 device_456
   📞 9876543211
```

### Credit Alerts
1. Tap **"⚙️ Settings"**
2. Set **Credit Alert** threshold (e.g., 5K)
3. Enable **Auto-Refresh**
4. Bot monitors every 60 seconds
5. Sends message when credit >= threshold:

```
🟢 NEW CREDIT ALERT

💵 Amount: ₹25,000.00
🏦 Bank: HDFC BANK
📱 Device: device_123
📞 Phone: 9876543210
💰 Balance: ₹85,000.00
🕐 Time: 2026-12-05 10:30:00

Firebase: https://app.firebaseio.com
```

### Bank Filter
1. Tap **"🏦 Bank Filter"**
2. Send bank names (one per line):
   ```
   HDFC BANK
   SBI
   ICICI
   AXIS
   PAYTM
   ```
3. Only these banks will show in balance + alerts

## Settings

| Setting | Description | Default |
|---------|-------------|---------|
| Min Balance | Minimum balance threshold | ₹5,000 |
| Credit Alert | Credit alert threshold | ₹5,000 |
| Device Filter | Online only OR All devices | Online |
| Bank Filter | Specific banks to show | All banks |
| Auto-Refresh | Auto-check for credits | Enabled |

## Commands

- `/start` - Main menu
- `/balance` - Quick balance check
- `/credits` - Recent credit alerts

## Deployment (Railway)

### 1. Push to GitHub
```bash
git init
git add .
git commit -m "Balance Monitor Bot"
git push origin main
```

### 2. Deploy on Railway
1. Connect GitHub repo to Railway
2. Set **Service Type**: Worker
3. Set environment variables:
   - `BOT_TOKEN` - Your Telegram bot token
   - `ADMIN_IDS` - Your Telegram user ID (comma-separated)
4. Deploy

### 3. Verify
- Check logs for "Bot started"
- Send `/start` to bot on Telegram

## Firebase URL Formats Supported

- `https://app-name.firebaseio.com`
- `https://app-name-default-rtdb.firebaseio.com`
- `https://app-name.firebasedatabase.app`
- `app-name.firebaseio.com` (auto-adds https://)

## TXT File Parsing

Bot intelligently extracts Firebase URLs and keys from messy text:

**Extracts:**
- Firebase URLs (firebaseio.com, firebasedatabase.app)
- Firebase keys/secrets (40+ character alphanumeric strings)
- Ignores junk text, labels, comments

**Example messy input:**
```
Server 1: https://app1.firebaseio.com
Key: aBcD1234EfGh5678IjKl9012MnOp3456QrSt7890
Random notes...
Server 2: app2-default-rtdb.firebaseio.com secret=xyz789...
```

## Balance Parsing

Bot extracts from bank SMS:
- Available balance
- Transaction amount
- Transaction type (credit/debit)
- Account last 4 digits
- Bank name (from sender)
- Phone number
- Network (Jio, Airtel, etc.)

**Supported SMS patterns:**
- "Your balance is Rs 5000"
- "Rs 1000 credited to your account"
- "Avl bal: INR 25000"
- "Debited Rs 500 from account XX1234"
- And 10+ more patterns

## Blocked Banks

Bot automatically filters out 100+ payment/banking service codes:
- MITLAB, BMBSECE, TIPSON, KFINTH, UJJIVN
- PAYTM, PHONEPE, GOOGLEPAY (if marked)
- And many more

## File Structure

```
balance_bot/
├── bot.py              # Main bot
├── requirements.txt    # Dependencies
├── README.md           # This file
├── data/               # JSON databases
│   ├── firebases.json  # Added Firebases
│   ├── settings.json   # Bot settings
│   ├── credits.json    # Credit history
│   └── devices.json    # Device cache
└── logs/               # Logs
    └── bot.log
```

## Support

- Telegram: @papiatma
- Logs: `/opt/data/balance_bot/logs/bot.log`

## License

Made with ❤️ by @papiatma
