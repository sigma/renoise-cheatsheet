#!/usr/bin/env python3
"""
Renoise Keybindings Exporter

Parses Renoise KeyBindings.xml and generates:
1. Human/LLM-readable markdown cheatsheet
2. Machine-readable JSON mapping file for bi-directional editing

Usage:
    python export.py                    # Auto-detect latest version
    python export.py --version V3.5.4   # Specific version
    python export.py --output ./output  # Custom output directory
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
import argparse
import json
import sys
import re


def find_latest_renoise_version():
    """
    Auto-detect the latest Renoise version by scanning preference directories.

    Returns:
        Path: Path to KeyBindings.xml for the latest version

    Raises:
        FileNotFoundError: If no Renoise installation is found
    """
    renoise_prefs = Path.home() / "Library" / "Preferences" / "Renoise"

    if not renoise_prefs.exists():
        raise FileNotFoundError(
            f"Renoise preferences directory not found at: {renoise_prefs}\n"
            "Please ensure Renoise is installed."
        )

    # Find all version directories (V*.*.*)
    version_dirs = list(renoise_prefs.glob("V*"))

    if not version_dirs:
        raise FileNotFoundError(
            f"No Renoise version directories found in: {renoise_prefs}\n"
            "Expected directories like 'V3.5.4'"
        )

    # Parse version numbers for proper sorting
    def parse_version(path):
        """Extract version tuple from path like V3.5.4 -> (3, 5, 4)"""
        match = re.match(r'V(\d+)\.(\d+)\.(\d+)', path.name)
        if match:
            return tuple(int(x) for x in match.groups())
        # Fallback: return path name for alphabetical sorting
        return (0, 0, 0)

    # Sort by version number (highest first)
    version_dirs.sort(key=parse_version, reverse=True)
    latest_version_dir = version_dirs[0]

    keybindings_path = latest_version_dir / "KeyBindings.xml"

    if not keybindings_path.exists():
        raise FileNotFoundError(
            f"KeyBindings.xml not found at: {keybindings_path}\n"
            f"Expected file in latest version directory: {latest_version_dir}"
        )

    return keybindings_path


def parse_keybindings(xml_path):
    """
    Parse KeyBindings.xml into a structured dictionary.

    Args:
        xml_path (Path): Path to KeyBindings.xml

    Returns:
        dict: Structured data with categories, topics, and bindings
        {
            'version': '3.5.4',
            'categories': [
                {
                    'name': 'Global',
                    'topics': {
                        'View': {
                            'bound': [
                                {'binding': 'Action Name', 'key': 'Shortcut', 'element': ElementTree.Element},
                                ...
                            ],
                            'unbound': [
                                {'binding': 'Action Name', 'element': ElementTree.Element},
                                ...
                            ]
                        }
                    }
                }
            ]
        }
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"Error: Failed to parse XML file: {xml_path}", file=sys.stderr)
        print(f"XML Parse Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Extract version from path (e.g., V3.5.4 -> 3.5.4)
    version_match = re.search(r'V(\d+\.\d+\.\d+)', str(xml_path))
    version = version_match.group(1) if version_match else "Unknown"

    data = {
        'version': version,
        'xml_path': str(xml_path),
        'categories': []
    }

    # Parse each category
    for category_elem in root.findall('.//Category'):
        identifier_elem = category_elem.find('Identifier')
        if identifier_elem is None:
            continue

        category_name = identifier_elem.text
        topics = {}

        # Parse keybindings within this category
        for kb_elem in category_elem.findall('.//KeyBinding'):
            topic_elem = kb_elem.find('Topic')
            binding_elem = kb_elem.find('Binding')
            key_elem = kb_elem.find('Key')

            if topic_elem is None or binding_elem is None:
                continue

            topic_name = topic_elem.text
            binding_name = binding_elem.text

            # Initialize topic if not exists
            if topic_name not in topics:
                topics[topic_name] = {'bound': [], 'unbound': []}

            # Add to bound or unbound list
            if key_elem is not None and key_elem.text:
                topics[topic_name]['bound'].append({
                    'binding': binding_name,
                    'key': key_elem.text,
                    'element': kb_elem
                })
            else:
                topics[topic_name]['unbound'].append({
                    'binding': binding_name,
                    'element': kb_elem
                })

        # Sort bindings alphabetically within each topic
        for topic_data in topics.values():
            topic_data['bound'].sort(key=lambda x: x['binding'])
            topic_data['unbound'].sort(key=lambda x: x['binding'])

        data['categories'].append({
            'name': category_name,
            'topics': topics
        })

    return data


def generate_xpath(category_name, topic_name, binding_name):
    """
    Generate XPath expression to locate a specific keybinding in XML.

    Args:
        category_name (str): Category identifier
        topic_name (str): Topic name
        binding_name (str): Binding name

    Returns:
        str: XPath expression
    """
    # Escape single quotes in strings for XPath
    def escape_xpath(s):
        if "'" not in s:
            return f"'{s}'"
        # Use concat if string contains single quotes
        parts = s.split("'")
        return "concat(" + ", \"'\", ".join(f"'{part}'" for part in parts) + ")"

    xpath = (
        f"//Category[Identifier={escape_xpath(category_name)}]"
        f"/KeyBindings/KeyBinding"
        f"[Topic={escape_xpath(topic_name)} and Binding={escape_xpath(binding_name)}]"
    )
    return xpath


def detect_collisions(data):
    """
    Detect keyboard shortcut collisions (same shortcut used for multiple actions).

    Args:
        data (dict): Parsed keybindings data

    Returns:
        dict: Collision information
        {
            'within_category': [...],  # Collisions within same category
            'across_categories': [...]  # Collisions across different categories
        }
    """
    collisions = {
        'within_category': [],
        'across_categories': []
    }

    # Track all shortcuts globally and per-category
    global_shortcuts = {}  # key -> [(category, topic, binding), ...]

    for category in data['categories']:
        category_name = category['name']
        category_shortcuts = {}  # key -> [(topic, binding), ...]

        for topic_name, topic_data in category['topics'].items():
            for item in topic_data['bound']:
                key = item['key']
                binding = item['binding']

                # Track within category
                if key not in category_shortcuts:
                    category_shortcuts[key] = []
                category_shortcuts[key].append((topic_name, binding))

                # Track globally
                if key not in global_shortcuts:
                    global_shortcuts[key] = []
                global_shortcuts[key].append((category_name, topic_name, binding))

        # Check for collisions within this category
        for key, bindings in category_shortcuts.items():
            if len(bindings) > 1:
                collisions['within_category'].append({
                    'category': category_name,
                    'shortcut': key,
                    'actions': bindings
                })

    # Check for collisions across categories
    for key, bindings in global_shortcuts.items():
        if len(bindings) > 1:
            # Group by category to see if it's across different categories
            categories = set(cat for cat, topic, binding in bindings)
            if len(categories) > 1:
                collisions['across_categories'].append({
                    'shortcut': key,
                    'actions': bindings
                })

    return collisions


def generate_mapping(data):
    """
    Generate mapping file that connects markdown to XML structure.

    Args:
        data (dict): Parsed keybindings data

    Returns:
        dict: Mapping structure for JSON serialization
    """
    mapping = {
        'version': data['version'],
        'generated': datetime.now().isoformat(),
        'xml_path': data['xml_path'],
        'bindings': {}
    }

    for category in data['categories']:
        category_name = category['name']
        mapping['bindings'][category_name] = {}

        for topic_name, topic_data in category['topics'].items():
            mapping['bindings'][category_name][topic_name] = {}

            # Add bound bindings
            for idx, item in enumerate(topic_data['bound']):
                binding_name = item['binding']
                mapping['bindings'][category_name][topic_name][binding_name] = {
                    'current_key': item['key'],
                    'xml_path': generate_xpath(category_name, topic_name, binding_name),
                    'xml_index': idx,
                    'is_bound': True
                }

            # Add unbound bindings
            for idx, item in enumerate(topic_data['unbound']):
                binding_name = item['binding']
                mapping['bindings'][category_name][topic_name][binding_name] = {
                    'current_key': None,
                    'xml_path': generate_xpath(category_name, topic_name, binding_name),
                    'xml_index': len(topic_data['bound']) + idx,
                    'is_bound': False
                }

    return mapping


def generate_markdown(data, mapping_filename, collisions=None):
    """
    Generate human/LLM-readable markdown cheatsheet.

    Args:
        data (dict): Parsed keybindings data
        mapping_filename (str): Name of the mapping file to reference
        collisions (dict): Optional collision information to include

    Returns:
        str: Markdown content
    """
    lines = []

    # Header
    lines.append("# Renoise Keyboard Shortcuts")
    lines.append(f"**Version:** {data['version']}")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Mapping File:** {mapping_filename}")
    lines.append("")
    lines.append("> **Note:** This file can be edited by humans or AI agents. After making changes,")
    lines.append("> run `python import.py` to write your modifications back to Renoise's config.")
    lines.append("> See AGENT_INSTRUCTIONS.md for details.")
    lines.append("")

    # Collision warnings (within-category only)
    if collisions and collisions['within_category']:
        lines.append("## ⚠️ Keyboard Shortcut Collisions Detected")
        lines.append("")
        lines.append(f"**{len(collisions['within_category'])} collision(s) within same category:**")
        lines.append("")
        for collision in collisions['within_category']:
            lines.append(f"- `{collision['shortcut']}` in **{collision['category']}**:")
            for topic, binding in collision['actions']:
                lines.append(f"  - {topic} > {binding}")
        lines.append("")
        lines.append("> **Note:** These collisions may cause conflicts in Renoise. Consider reassigning one of these shortcuts.")
        lines.append("")
        lines.append("---")
        lines.append("")

    # Table of Contents
    lines.append("## Table of Contents")
    for category in data['categories']:
        anchor = category['name'].lower().replace(' ', '-').replace('/', '')
        lines.append(f"- [{category['name']}](#{anchor})")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Content sections
    for category in data['categories']:
        category_name = category['name']
        anchor = category_name.lower().replace(' ', '-').replace('/', '')

        lines.append(f"## {category_name}")
        lines.append("")

        # Sort topics alphabetically
        sorted_topics = sorted(category['topics'].items())

        for topic_name, topic_data in sorted_topics:
            lines.append(f"### {topic_name}")
            lines.append("")

            # Bound shortcuts table
            if topic_data['bound']:
                lines.append("| Shortcut | Action |")
                lines.append("|----------|--------|")
                for item in topic_data['bound']:
                    shortcut = item['key']
                    action = item['binding']
                    lines.append(f"| {shortcut} | {action} |")
                lines.append("")

            # Unbound actions list
            if topic_data['unbound']:
                lines.append("**Unbound Actions:**")
                for item in topic_data['unbound']:
                    lines.append(f"- {item['binding']}")
                lines.append("")

        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def main():
    """Main entry point for the export script."""
    parser = argparse.ArgumentParser(
        description="Export Renoise keybindings to Markdown and JSON mapping",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--version',
        help='Specific Renoise version (e.g., V3.5.4)',
        default=None
    )
    parser.add_argument(
        '--output',
        help='Output directory (default: ./output)',
        default='./output'
    )

    args = parser.parse_args()

    # Determine XML path
    if args.version:
        xml_path = (
            Path.home() / "Library" / "Preferences" / "Renoise" /
            args.version / "KeyBindings.xml"
        )
        if not xml_path.exists():
            print(f"Error: KeyBindings.xml not found at: {xml_path}", file=sys.stderr)
            sys.exit(1)
    else:
        try:
            xml_path = find_latest_renoise_version()
            print(f"Auto-detected version: {xml_path.parent.name}")
        except FileNotFoundError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    # Parse keybindings
    print(f"Parsing: {xml_path}")
    data = parse_keybindings(xml_path)

    # Count statistics
    total_bound = sum(
        len(topic_data['bound'])
        for category in data['categories']
        for topic_data in category['topics'].values()
    )
    total_unbound = sum(
        len(topic_data['unbound'])
        for category in data['categories']
        for topic_data in category['topics'].values()
    )

    print(f"Found {len(data['categories'])} categories")
    print(f"Found {total_bound} bound shortcuts")
    print(f"Found {total_unbound} unbound actions")

    # Detect collisions (within-category only - across-category is intentional)
    collisions = detect_collisions(data)
    total_within = len(collisions['within_category'])

    if total_within > 0:
        print(f"\n⚠️  Warning: Found {total_within} keyboard shortcut collision(s) within categories")
        print("These may cause conflicts in Renoise:\n")

        for collision in collisions['within_category']:
            print(f"  {collision['shortcut']} in {collision['category']}:")
            for topic, binding in collision['actions']:
                print(f"    - {topic} > {binding}")

        print("\nConsider reassigning one of these shortcuts to avoid conflicts.\n")

    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate and write mapping file
    mapping_filename = "renoise-shortcuts.mapping.json"
    mapping_path = output_dir / mapping_filename
    mapping_data = generate_mapping(data)

    print(f"Writing mapping: {mapping_path}")
    with open(mapping_path, 'w') as f:
        json.dump(mapping_data, f, indent=2)

    # Generate and write markdown file
    markdown_filename = "renoise-shortcuts.md"
    markdown_path = output_dir / markdown_filename
    markdown_content = generate_markdown(data, mapping_filename, collisions)

    print(f"Writing markdown: {markdown_path}")
    with open(markdown_path, 'w') as f:
        f.write(markdown_content)

    print("\nExport complete!")
    print(f"  - Markdown: {markdown_path}")
    print(f"  - Mapping:  {mapping_path}")


if __name__ == '__main__':
    main()
