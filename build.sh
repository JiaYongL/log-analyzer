#!/bin/bash
set -e

echo "=== Log Analyzer Build Script ==="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get version from pyproject.toml
VERSION=$(grep "^version =" pyproject.toml | head -1 | sed 's/version = "\(.*\)"/\1/')
echo -e "${GREEN}Building version: ${VERSION}${NC}"
echo ""

# Check for required tools
echo "Checking required tools..."
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found"
    exit 1
fi

if ! command -v git &> /dev/null; then
    echo "Warning: git not found (optional)"
fi

echo ""

# Run tests
echo -e "${YELLOW}Running tests...${NC}"
python3 -m pytest tests/ -v --tb=short
if [ $? -ne 0 ]; then
    echo "Error: Tests failed"
    exit 1
fi
echo -e "${GREEN}✓ Tests passed${NC}"
echo ""

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf dist/ build/
echo -e "${GREEN}✓ Cleaned${NC}"
echo ""

# Build the package
echo -e "${YELLOW}Building package...${NC}"
python3 -m build
if [ $? -ne 0 ]; then
    echo "Error: Build failed"
    exit 1
fi
echo -e "${GREEN}✓ Build successful${NC}"
echo ""

# List built files
echo "Built files:"
ls -lh dist/
echo ""

# Calculate checksums
echo "Checksums:"
cd dist
shasum * > SHA256SUMS
cat SHA256SUMS
cd ..
echo ""

echo -e "${GREEN}=== Build Complete ===${NC}"
echo ""
echo "To test locally:"
echo "  pip install dist/log_analyzer-${VERSION}-py3-none-any.whl"
echo ""
echo "To upload to PyPI:"
echo "  python -m twine upload dist/*"
echo ""
echo "To upload to TestPyPI:"
echo "  python -m twine upload --repository testpypi dist/*"
