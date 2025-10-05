# Complete Deployment Guide
## MCP Inline Agent Project - Teams Integration

---

## 📋 Pre-Deployment Checklist

- [ ] AWS Account with Bedrock access
- [ ] EC2 instance running (Amazon Linux 2 or Ubuntu)
- [ ] Amazon Q CLI installed on EC2
- [ ] Python 3.11+ on EC2
- [ ] AWS credentials configured
- [ ] Microsoft Teams (Standard plan)
- [ ] Git installed (for Inline Agent SDK)

---

## 🚀 Step 1: Deploy Lambda Function

### 1.1 Prepare Lambda Files

```bash
cd MCP_inlineagent_project/lambda
```

### 1.2 Edit deploy.sh

```bash
nano deploy.sh

# Set these variables:
FUNCTION_NAME="teams-bedrock-webhook"
REGION="us-east-1"
ROLE_ARN="arn:aws:iam::YOUR_ACCOUNT:role/YOUR_LAMBDA_ROLE"
```

### 1.3 Create Lambda Execution Role (if needed)

```bash
# Create trust policy
cat > trust-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

# Create role
aws iam create-role \
  --role-name lambda-teams-bedrock-role \
  --assume-role-policy-document file://trust-policy.json

# Attach basic execution policy
aws iam attach-role-policy \
  --role-name lambda-teams-bedrock-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

# Attach VPC execution policy (if Lambda in VPC)
aws iam attach-role-policy \
  --role-name lambda-teams-bedrock-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole
```

### 1.4 Deploy Lambda

```bash
chmod +x deploy.sh
./deploy.sh

# You'll be prompted for:
# - TEAMS_WEBHOOK_SECRET (set this in Teams later)
# - EC2_ENDPOINT (e.g., http://10.0.1.50:5000)
# - EC2_API_KEY (generate with: openssl rand -hex 32)
```

### 1.5 Configure Lambda VPC (if EC2 in private subnet)

```bash
aws lambda update-function-configuration \
  --function-name teams-bedrock-webhook \
  --vpc-config SubnetIds=subnet-xxx,subnet-yyy,SecurityGroupIds=sg-zzz \
  --region us-east-1
```

### 1.6 Note Lambda Function URL

```bash
aws lambda get-function-url-config \
  --function-name teams-bedrock-webhook \
  --region us-east-1

# Save this URL - you'll need it for Teams
```

---

## 🖥️ Step 2: Deploy EC2 Server

### 2.1 Upload Files to EC2

```bash
# From your local machine
cd MCP_inlineagent_project
scp -r ec2_server ssm-user@your-ec2-ip:/home/ssm-user/
```

### 2.2 SSH to EC2

```bash
ssh ssm-user@your-ec2-ip
cd /home/ssm-user/ec2_server
```

### 2.3 Run Installation

```bash
chmod +x install.sh
./install.sh
```

### 2.4 Configure Environment

```bash
nano .env

# Set these required values:
AWS_REGION=us-east-1
AWS_PROFILE=default
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
Q_CLI_PATH=/usr/local/bin/q
API_KEY=<same_as_lambda_EC2_API_KEY>
FLASK_PORT=5000
```

### 2.5 Test Q CLI

```bash
q --version
aws sts get-caller-identity
```

### 2.6 Start Server

```bash
source venv/bin/activate
python app.py

# Should see:
# INFO:bedrock-server:Starting Flask server on 0.0.0.0:5000
```

### 2.7 Test Health Endpoint

```bash
# In another terminal
curl http://localhost:5000/health

# Should return: {"status":"healthy","service":"bedrock-server","version":"1.0.0"}
```

### 2.8 Setup as System Service (Optional)

```bash
sudo nano /etc/systemd/system/bedrock-server.service
```

```ini
[Unit]
Description=Bedrock Server - MCP Inline Agent
After=network.target

[Service]
Type=simple
User=ssm-user
WorkingDirectory=/home/ssm-user/ec2_server
ExecStart=/home/ssm-user/ec2_server/venv/bin/python app.py
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1
EnvironmentFile=/home/ssm-user/ec2_server/.env

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable bedrock-server
sudo systemctl start bedrock-server
sudo systemctl status bedrock-server
```

---

## 🔐 Step 3: Configure Security Groups

### 3.1 Lambda Security Group

```bash
# Allow outbound to EC2 on port 5000
aws ec2 authorize-security-group-egress \
  --group-id sg-lambda-xxx \
  --protocol tcp \
  --port 5000 \
  --source-group sg-ec2-xxx
```

### 3.2 EC2 Security Group

```bash
# Allow inbound from Lambda on port 5000
aws ec2 authorize-security-group-ingress \
  --group-id sg-ec2-xxx \
  --protocol tcp \
  --port 5000 \
  --source-group sg-lambda-xxx
```

---

## 👥 Step 4: Configure Microsoft Teams

### 4.1 Create Outgoing Webhook

1. Open Microsoft Teams
2. Go to your team/channel
3. Click **···** (More options) → **Manage team**
4. Go to **Apps** tab
5. Click **Create an outgoing webhook**

### 4.2 Webhook Configuration

```
Name: AWSBot
Callback URL: <Your Lambda Function URL>
Description: AI-powered AWS operations assistant
```

**Example:**
```
Name: AWSBot
Callback URL: https://abc123.lambda-url.us-east-1.on.aws/
Description: Query AWS resources using natural language
```

### 4.3 Copy Security Token

After creating webhook, Teams will show a security token.

**Example:** `abc123def456ghi789...`

**IMPORTANT:** Copy this token immediately!

### 4.4 Update Lambda Environment

```bash
aws lambda update-function-configuration \
  --function-name teams-bedrock-webhook \
  --environment "Variables={TEAMS_WEBHOOK_SECRET=<token_from_teams>,EC2_ENDPOINT=http://10.0.1.50:5000,EC2_API_KEY=<your_api_key>}" \
  --region us-east-1
```

---

## 🧪 Step 5: Test End-to-End

### 5.1 Test from Teams

In Microsoft Teams, type:

```
@AWSBot what is my AWS account ID?
```

**Expected Flow:**
1. Teams sends webhook to Lambda
2. Lambda validates HMAC
3. Lambda forwards to EC2
4. EC2 calls Bedrock
5. Bedrock spawns MCP server
6. Q CLI executes
7. Response flows back to Teams

### 5.2 Check Lambda Logs

```bash
aws logs tail /aws/lambda/teams-bedrock-webhook --follow
```

Look for:
- `HMAC validation successful`
- `Forwarding to EC2`
- `EC2 response status: 200`

### 5.3 Check EC2 Logs

```bash
ssh to EC2
tail -f /home/ssm-user/ec2_server/logs/app.log

# Or if using systemd:
sudo journalctl -u bedrock-server -f
```

Look for:
- `Query from <user>: what is my AWS account ID?`
- `Invoking agent`
- `✅ Agent created`
- `Response length: X chars`

### 5.4 Troubleshooting Tests

**Test 1: Lambda → EC2 Connection**

```bash
# From Lambda console, test event:
{
  "body": "{\"text\":\"test\"}",
  "headers": {"Authorization": "HMAC test"}
}
```

**Test 2: EC2 Direct**

```bash
# On EC2:
curl -X POST http://localhost:5000/bedrock-query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your_api_key" \
  -d '{"query":"what is my AWS account ID?"}'
```

**Test 3: MCP Server**

```bash
# On EC2:
cd /home/ssm-user/ec2_server
source venv/bin/activate
python mcp/server/q_cli_mcp_server.py

# Should see:
# Q CLI MCP Server - Setup-2 (Inline Agent)
# Q CLI found ✓
# MCP Server ready
```

---

## 📊 Step 6: Monitoring Setup

### 6.1 CloudWatch Logs

Lambda logs are automatic. For EC2:

```bash
# Install CloudWatch agent
sudo yum install amazon-cloudwatch-agent

# Configure
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-config-wizard

# Start
sudo systemctl start amazon-cloudwatch-agent
```

### 6.2 CloudWatch Metrics

Create custom metrics:

```python
# In ec2_server/utils/metrics.py
import boto3

cloudwatch = boto3.client('cloudwatch')

def log_query_metric(duration, success):
    cloudwatch.put_metric_data(
        Namespace='AIChatOps',
        MetricData=[{
            'MetricName': 'QueryDuration',
            'Value': duration,
            'Unit': 'Seconds'
        }]
    )
```

### 6.3 Set Up Alarms

```bash
# Lambda errors
aws cloudwatch put-metric-alarm \
  --alarm-name teams-lambda-errors \
  --alarm-description "Alert on Lambda errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold

# EC2 health checks
aws cloudwatch put-metric-alarm \
  --alarm-name ec2-bedrock-health \
  --metric-name StatusCheckFailed \
  --namespace AWS/EC2 \
  --statistic Maximum \
  --period 60 \
  --threshold 1 \
  --comparison-operator GreaterThanThreshold
```

---

## 🔧 Step 7: Production Hardening

### 7.1 Enable HTTPS for EC2 (Optional)

```bash
# Generate self-signed cert
openssl req -x509 -newkey rsa:4096 -nodes \
  -out cert.pem -keyout key.pem -days 365

# Update app.py
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, 
            ssl_context=('cert.pem', 'key.pem'))
```

### 7.2 Setup Log Rotation

```bash
sudo nano /etc/logrotate.d/bedrock-server
```

```
/home/ssm-user/ec2_server/logs/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 ssm-user ssm-user
    sharedscripts
    postrotate
        systemctl reload bedrock-server
    endscript
}
```

### 7.3 Setup Backup

```bash
# Backup script
cat > /home/ssm-user/backup.sh <<'EOF'
#!/bin/bash
tar -czf /home/ssm-user/backups/ec2_server_$(date +%Y%m%d).tar.gz \
  /home/ssm-user/ec2_server
aws s3 cp /home/ssm-user/backups/ s3://your-backup-bucket/ --recursive
EOF

chmod +x /home/ssm-user/backup.sh

# Add to crontab
crontab -e
# Add: 0 2 * * * /home/ssm-user/backup.sh
```

---

## ✅ Deployment Verification Checklist

### Lambda
- [ ] Function deployed successfully
- [ ] Function URL created
- [ ] Environment variables set
- [ ] VPC configured (if needed)
- [ ] Security group allows outbound to EC2
- [ ] Test invocation works
- [ ] CloudWatch logs visible

### EC2
- [ ] Code uploaded
- [ ] Installation completed
- [ ] .env configured
- [ ] Q CLI working
- [ ] Server starts successfully
- [ ] Health endpoint responds
- [ ] Security group allows inbound from Lambda
- [ ] Systemd service running (if configured)

### Teams
- [ ] Outgoing webhook created
- [ ] Callback URL set to Lambda Function URL
- [ ] Security token copied
- [ ] Lambda environment updated with token
- [ ] Test @mention works
- [ ] Response received in Teams

### Integration
- [ ] End-to-end test successful
- [ ] Logs show complete flow
- [ ] Response time acceptable (<10s)
- [ ] Error handling works
- [ ] Multiple queries work
- [ ] Different users work

---

## 🚨 Common Issues & Solutions

### Issue 1: Teams Returns "Service Unavailable"

**Cause:** Lambda can't reach EC2

**Solution:**
```bash
# Check security groups
# Check Lambda VPC configuration
# Test Lambda → EC2 connectivity
```

### Issue 2: "Unauthorized" in Teams

**Cause:** HMAC validation failing

**Solution:**
```bash
# Verify TEAMS_WEBHOOK_SECRET matches Teams token
aws lambda get-function-configuration \
  --function-name teams-bedrock-webhook \
  --query 'Environment.Variables.TEAMS_WEBHOOK_SECRET'
```

### Issue 3: "Q CLI not found"

**Cause:** Q CLI not installed or wrong path

**Solution:**
```bash
# On EC2:
which q
# Update Q_CLI_PATH in .env
```

### Issue 4: "Model not available"

**Cause:** Bedrock model access not enabled

**Solution:**
```bash
# AWS Console → Bedrock → Model access
# Enable Claude 3.5 Sonnet v2
```

### Issue 5: Slow Response (>30s timeout)

**Cause:** Complex query taking too long

**Solution:**
- Increase Lambda timeout to 30s (max for Function URL)
- Or implement async pattern with callback
- Or advise users to simplify queries

---

## 📚 Next Steps

1. **Monitor for 24 hours** - Check logs, performance
2. **Train users** - Share usage examples
3. **Document common queries** - Create cheat sheet
4. **Setup alerts** - CloudWatch alarms
5. **Plan scaling** - If usage grows

---

## 📞 Support Contacts

- **Lambda Issues:** Check CloudWatch Logs
- **EC2 Issues:** SSH and check systemd logs
- **Teams Issues:** Check Teams webhook config
- **Bedrock Issues:** Check AWS Bedrock console

---

## 🎉 Deployment Complete!

Your AIChatOps solution is now live! Users can @mention the bot in Teams to perform AWS operations.

**Test it:** `@AWSBot list all EC2 instances in us-east-1`

Congratulations! 🚀