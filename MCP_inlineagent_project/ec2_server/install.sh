#!/bin/bash
set -e

echo "🚀 Installing EC2 Server"

# Create venv
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Install Inline Agent SDK
if [ ! -d "/tmp/bedrock-samples" ]; then
    git clone https://github.com/awslabs/amazon-bedrock-agent-samples.git /tmp/bedrock-samples
fi
pip install /tmp/bedrock-samples/src/InlineAgent

# Create .env
if [ ! -f ".env" ]; then
    cp ../.env.example .env
    echo "✅ Created .env - please configure"
fi

echo "✅ Installation complete!"
echo "Next: Configure .env and run 'python app.py'"