#!/bin/bash

# Deploy TED Tender Monitor to Fly.io with persistent storage
# This script automates the deployment process

set -e  # Exit on error

FLYCTL="/Users/iazadzhi/.fly/bin/flyctl"
APP_NAME="ted-tender-monitor"
REGION="ams"
VOLUME_NAME="data"
VOLUME_SIZE=1

echo "========================================"
echo "  TED Tender Monitor Deployment"
echo "========================================"
echo ""

# Check if flyctl is installed
if [ ! -f "$FLYCTL" ]; then
    echo "❌ Fly CLI not found. Installing..."
    curl -L https://fly.io/install.sh | sh
    echo "✅ Fly CLI installed"
fi

# Check authentication
echo "Checking Fly.io authentication..."
if ! $FLYCTL auth whoami > /dev/null 2>&1; then
    echo "❌ Not authenticated. Please login:"
    $FLYCTL auth login
    echo "✅ Authentication successful"
else
    echo "✅ Already authenticated as: $($FLYCTL auth whoami)"
fi

# Check if volume exists
echo ""
echo "Checking for existing volume..."
if $FLYCTL volumes list --app $APP_NAME | grep -q "$VOLUME_NAME"; then
    echo "✅ Volume '$VOLUME_NAME' already exists"
else
    echo "📦 Creating persistent volume..."
    $FLYCTL volumes create $VOLUME_NAME \
        --size $VOLUME_SIZE \
        --region $REGION \
        --app $APP_NAME
    echo "✅ Volume created successfully"
fi

# Deploy application
echo ""
echo "🚀 Deploying application..."
$FLYCTL deploy

# Wait for deployment
echo ""
echo "⏳ Waiting for deployment to complete..."
sleep 5

# Check status
echo ""
echo "📊 Application status:"
$FLYCTL status

# Show logs
echo ""
echo "📋 Recent logs:"
$FLYCTL logs --lines 20

echo ""
echo "========================================"
echo "  Deployment Complete!"
echo "========================================"
echo ""
echo "🌐 URL: https://$APP_NAME.fly.dev"
echo ""
echo "Next steps:"
echo "1. Create demo user:"
echo "   curl -X POST https://$APP_NAME.fly.dev/api/auth/register \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"email\":\"user@example.com\",\"username\":\"demo_user\",\"password\":\"User123!\",\"company_name\":\"Demo Company Ltd\"}'"
echo ""
echo "2. Open application:"
echo "   $FLYCTL open"
echo ""
echo "3. View logs:"
echo "   $FLYCTL logs"
echo ""
