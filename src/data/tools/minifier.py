import sys
from pathlib import Path
from css_html_js_minify import html_minify  # Changed import
from csscompressor import compress as css_compress
from jsmin import jsmin
import argparse


def minify_html(input_file, output_file):
    """Minify HTML file"""
    try:
        with open(input_file, "r", encoding="utf-8") as f:
            content = f.read()

        minified = html_minify(content)

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(minified)

        _print_stats(content, minified, "HTML")

    except Exception as e:
        print(f"❌ Error minifying HTML: {str(e)}")


def minify_css(input_file, output_file):
    """Minify CSS file"""
    try:
        with open(input_file, "r", encoding="utf-8") as f:
            content = f.read()

        minified = css_compress(content)

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(minified)

        _print_stats(content, minified, "CSS")

    except Exception as e:
        print(f"❌ Error minifying CSS: {str(e)}")


def minify_js(input_file, output_file):
    """Minify JavaScript file"""
    try:
        with open(input_file, "r", encoding="utf-8") as f:
            content = f.read()

        # TODO: change of minifier library but one that uglyfies the code
        # instead of just removing spaces and comments
        minified = jsmin(content)

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(minified)

        _print_stats(content, minified, "JavaScript")

    except Exception as e:
        print(f"❌ Error minifying JavaScript: {str(e)}")


def _print_stats(original, minified, file_type):
    """Print minification statistics"""
    original_size = len(original)
    minified_size = len(minified)
    reduction = ((original_size - minified_size) / original_size) * 100

    print(f"\n{file_type} Minification Stats:")
    print(f"Original size: {original_size:,} bytes")
    print(f"Minified size: {minified_size:,} bytes")
    print(f"Reduction: {reduction:.1f}%")


def main():
    parser = argparse.ArgumentParser(
        description="Minify HTML, CSS and JavaScript files"
    )
    parser.add_argument("input", help="Input file path")
    parser.add_argument("-o", "--output", help="Output file path")
    parser.add_argument(
        "-t", "--type", choices=["html", "css", "js"], help="Force file type (optional)"
    )

    args = parser.parse_args()

    input_path = Path(args.input)

    if not input_path.exists():
        print(f"❌ Input file {input_path} does not exist")
        return

    # Determine file type
    if args.type:
        file_type = args.type
    else:
        file_type = input_path.suffix.lower()[1:]

    # Set output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.parent / f"{input_path.stem}.min{input_path.suffix}"

    # Call appropriate minifier
    if file_type == "html":
        minify_html(input_path, output_path)
    elif file_type == "css":
        minify_css(input_path, output_path)
    elif file_type == "js":
        minify_js(input_path, output_path)
    else:
        print(f"❌ Unsupported file type: {file_type}")
        return

    print(f"✅ Minified file saved to: {output_path}")


if __name__ == "__main__":
    main()
