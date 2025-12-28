#!/bin/bash

echo "=== OpenAI API Key Setup Verification ==="

# Check if key is set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "❌ OPENAI_API_KEY environment variable is not set"
    echo ""
    echo "To fix this issue, you have three options:"
    echo ""
    echo "Option 1: Set a real OpenAI API key"
    echo "  export OPENAI_API_KEY='sk-your-actual-key-here'"
    echo ""
    echo "Option 2: Set a dummy key for development"
    echo "  export OPENAI_API_KEY='sk-dummy-key-for-development'"
    echo ""
    echo "Option 3: Use an alternative LLM provider"
    echo "  export ANTHROPIC_API_KEY='your-anthropic-key'"
    echo ""
    echo "For detailed instructions, see: openai_api_key_fix_guide.md"
    exit 1
fi

echo "✅ OPENAI_API_KEY is set"

# Test API key validity (only if it doesn't look like a dummy key)
if [[ "$OPENAI_API_KEY" != *"dummy"* ]] && [[ "$OPENAI_API_KEY" != *"test"* ]]; then
    echo "Testing API key validity..."
    response=$(curl -s -w "%{http_code}" -o /dev/null \
        -H "Authorization: Bearer $OPENAI_API_KEY" \
        https://api.openai.com/v1/models)

    if [ "$response" = "200" ]; then
        echo "✅ OpenAI API key is valid"
    else
        echo "⚠️  OpenAI API key validation failed (HTTP $response)"
        echo "The key may be invalid or you may have exceeded rate limits"
        echo "Please check your API key at: https://platform.openai.com/api-keys"
    fi
else
    echo "ℹ️  Using dummy/development key - AI agents will not function properly"
fi

echo ""
echo "🎉 OpenAI setup verification complete!"
echo ""
echo "You can now try running your Terminal-Bench task again:"
echo "  uv run tb run --task-id 'fix-cron' --agent terminus --model gpt-4"
