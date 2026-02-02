# SpiceJarLids

Generate beautiful PDF sticker sheets for spice jar lids with colorful gradient backgrounds and emoji-style category icons.

![Python](https://img.shields.io/badge/python-3.7+-blue.svg)

## Features

- 🎨 **Colorful gradient backgrounds** - Each spice category has a unique color scheme
- 🖼️ **Emoji-style icons** - Uses [Twemoji](https://twemoji.twitter.com/) SVG icons for food categories
- 📄 **Multiple templates** - Grid layout or Avery 22612 label sheets
- 🔧 **Highly customizable** - Adjustable sizes, margins, and offsets
- 🖨️ **Print-ready PDFs** - High-quality vector output with optional cut lines

## Supported Categories

Each category has its own color and icon:

| Category | Color | Icon |
|----------|-------|------|
| Seafood | Teal | 🐟 |
| Pork | Pink | 🐖 |
| Chicken | Yellow | 🍗 |
| Steak | Red | 🥩 |
| Vegetables | Green | 🥦 |
| Pasta | Orange | 🍝 |
| Baking | Lavender | 🧁 |
| Hot Cocoa | Brown | ☕ |
| Tacos | — | 🌮 |
| Burgers | — | 🍔 |
| Sandwiches | — | 🥪 |
| Pizza | — | 🍕 |
| Stir-Fry | — | 🥡 |
| Soup | — | 🍲 |
| Rice | — | 🍚 |
| BBQ | — | 🍖 |
| Popcorn | — | 🍿 |
| Mushrooms | — | 🍄 |

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Setup

1. Clone the repository **with submodules** (required for Twemoji icons):

```powershell
git clone --recurse-submodules <repo-url>
```

Or if you've already cloned without submodules:

```powershell
git submodule update --init --recursive
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```


## Usage

### Quick Start (Defaults)

Run without arguments to generate 2-inch stickers for Avery 22612 labels using the default `spices_icons.csv`:

```powershell
python main.py
```

### Command Line Options

```powershell
python main.py --input <csv_file> --mode <small|large> [options]
```

#### Required Arguments

| Argument | Description |
|----------|-------------|
| `--input` | Path to CSV file with spice data |
| `--mode` | Sticker size: `small` (1 inch) or `large` (2 inch) |

#### Optional Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--out` | Auto | Output PDF filename |
| `--no-cut-lines` | False | Disable cut line circles |
| `--template` | `grid` | Layout template: `grid` or `avery22612` |
| `--content-diameter-in` | Auto | Sticker content diameter in inches |
| `--x-offset-in` | 0.0 | Horizontal offset adjustment |
| `--y-offset-in` | 0.0 | Vertical offset adjustment |
| `--show-label-outline` | False | Show label boundary outline (Avery mode) |

#### Avery 22612 Specific Options

| Argument | Default | Description |
|----------|---------|-------------|
| `--avery-left-margin-in` | 0.5 | Left margin in inches |
| `--avery-top-margin-in` | 0.5625 | Top margin in inches |
| `--avery-h-pitch-in` | 2.75 | Horizontal spacing between labels |
| `--avery-v-pitch-in` | 2.625 | Vertical spacing between labels |
| `--avery-label-diameter-in` | 2.0 | Physical label diameter |

### Examples

**Generate large stickers with custom CSV:**
```powershell
python main.py --input my_spices.csv --mode large
```

**Generate small stickers in grid layout:**
```powershell
python main.py --input spices_icons.csv --mode small --template grid
```

**Avery 22612 labels with offset adjustment:**
```powershell
python main.py --input spices_icons.csv --mode large --template avery22612 --x-offset-in 0.1 --y-offset-in -0.05
```

## CSV File Format

The CSV file supports two formats:

### Format 1: Icons Column (Pipe-Separated)

```csv
spice,icons
Italian Seasoning,Pasta|Pizza|Vegetables
Cajun Blend,Seafood|Chicken|Rice
```

### Format 2: Category Columns (Checkbox Style)

```csv
spice,Seafood,Pork,Chicken,Steak,Vegetables
Italian Seasoning,,,,,x
Cajun Blend,x,,x,,,
```

Mark categories with `x`, `true`, `1`, `yes`, or `y`.

## Output

The script generates a multi-page PDF with:

- Circular stickers arranged on letter-size pages (8.5" × 11")
- Gradient backgrounds based on spice categories
- Silver ring border effect
- Category icons centered on each sticker
- Optional cut lines for manual cutting

## Project Structure

```
SpiceJarLids/
├── main.py              # Main script
├── requirements.txt     # Python dependencies
├── spices_icons.csv     # Sample spice data
├── README.md            # This file
└── vendor/
    └── twemoji/         # Twemoji SVG icon assets
        └── assets/
            └── svg/     # SVG emoji icons
```

## Dependencies

- **Pillow** - Image processing for gradient generation
- **ReportLab** - PDF generation
- **svglib** - SVG rendering in PDFs

## License

This project uses [Twemoji](https://twemoji.twitter.com/) graphics which are licensed under [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Troubleshooting

**No rows found error:**
- Ensure your CSV has valid category values in the `icons` column or marked category columns

**Icons not appearing:**
- Verify the `vendor/twemoji/assets/svg/` directory contains the SVG files
- Check that category names match exactly (case-sensitive)

**Print alignment issues:**
- Use `--x-offset-in` and `--y-offset-in` to fine-tune positioning for your printer
- Use `--show-label-outline` to visualize label boundaries during testing
