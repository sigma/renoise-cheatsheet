#!/usr/bin/env python3
"""
Renoise Keybindings Importer

Reads modified markdown cheatsheet and writes changes back to KeyBindings.xml.

Usage:
    python import.py                    # Use default paths from output/
    python import.py --dry-run          # Show changes without writing
    python import.py --no-backup        # Skip automatic backup (not recommended)
    python import.py --markdown output/renoise-shortcuts.md --mapping output/renoise-shortcuts.mapping.json
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
import argparse
import json
import sys
import re
import shutil


def parse_markdown(md_path):
    """
    Parse markdown file to extract keybinding modifications.

    Args:
        md_path (Path): Path to markdown file

    Returns:
        dict: Parsed structure {category: {topic: {action: shortcut or None}}}
    """
    with open(md_path, 'r') as f:
        content = f.read()

    data = {}
    current_category = None
    current_topic = None

    lines = content.split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Category header (## Category Name)
        if line.startswith('## ') and not line.startswith('## Table of Contents'):
            current_category = line[3:].strip()
            if current_category not in data:
                data[current_category] = {}
            i += 1
            continue

        # Topic header (### Topic Name)
        if line.startswith('### '):
            current_topic = line[4:].strip()
            if current_category and current_topic not in data[current_category]:
                data[current_category][current_topic] = {}
            i += 1
            continue

        # Table row (| Shortcut | Action |)
        if current_category and current_topic and line.startswith('|') and not line.startswith('|---'):
            # Skip table header
            if 'Shortcut' in line and 'Action' in line:
                i += 1
                continue

            # Parse table row
            parts = [p.strip() for p in line.split('|')]
            if len(parts) >= 3:  # ['', 'Shortcut', 'Action', '']
                shortcut = parts[1]
                action = parts[2]
                if shortcut and action:
                    data[current_category][current_topic][action] = shortcut
            i += 1
            continue

        # Unbound actions list (- Action Name)
        if current_category and current_topic and line.startswith('- '):
            # Check if we're in the unbound section
            if i > 0 and '**Unbound Actions:**' in lines[i-1]:
                action = line[2:].strip()
                data[current_category][current_topic][action] = None
            i += 1
            continue

        i += 1

    return data


def load_mapping(mapping_path):
    """
    Load the mapping file that connects markdown to XML.

    Args:
        mapping_path (Path): Path to mapping JSON file

    Returns:
        dict: Mapping data
    """
    with open(mapping_path, 'r') as f:
        return json.load(f)


def detect_changes(parsed_markdown, mapping):
    """
    Detect changes between markdown and original mapping.

    Args:
        parsed_markdown (dict): Parsed markdown data
        mapping (dict): Original mapping data

    Returns:
        list: List of change dictionaries
    """
    changes = []

    # Check all bindings in mapping
    for category_name, category_data in mapping['bindings'].items():
        for topic_name, topic_data in category_data.items():
            for binding_name, binding_info in topic_data.items():
                original_key = binding_info['current_key']
                xml_path = binding_info['xml_path']

                # Get current key from markdown
                current_key = None
                if (category_name in parsed_markdown and
                    topic_name in parsed_markdown[category_name] and
                    binding_name in parsed_markdown[category_name][topic_name]):
                    current_key = parsed_markdown[category_name][topic_name][binding_name]

                # Detect change
                if current_key != original_key:
                    change_type = 'modified'
                    if original_key is None and current_key is not None:
                        change_type = 'newly_bound'
                    elif original_key is not None and current_key is None:
                        change_type = 'newly_unbound'

                    changes.append({
                        'type': change_type,
                        'category': category_name,
                        'topic': topic_name,
                        'binding': binding_name,
                        'old_key': original_key,
                        'new_key': current_key,
                        'xml_path': xml_path
                    })

    # Check for new bindings in markdown that aren't in mapping
    for category_name, category_data in parsed_markdown.items():
        for topic_name, topic_data in category_data.items():
            for binding_name, current_key in topic_data.items():
                if (category_name not in mapping['bindings'] or
                    topic_name not in mapping['bindings'][category_name] or
                    binding_name not in mapping['bindings'][category_name][topic_name]):
                    changes.append({
                        'type': 'warning_new_action',
                        'category': category_name,
                        'topic': topic_name,
                        'binding': binding_name,
                        'new_key': current_key,
                        'xml_path': None
                    })

    return changes


def detect_import_collisions(parsed_markdown):
    """
    Detect keyboard shortcut collisions within categories in the modified markdown.

    Args:
        parsed_markdown (dict): Parsed markdown data

    Returns:
        list: List of collision dictionaries
    """
    collisions = []

    for category_name, category_data in parsed_markdown.items():
        # Track shortcuts within this category
        category_shortcuts = {}  # key -> [(topic, binding), ...]

        for topic_name, topic_data in category_data.items():
            for binding_name, key in topic_data.items():
                # Skip unbound actions
                if key is None:
                    continue

                if key not in category_shortcuts:
                    category_shortcuts[key] = []
                category_shortcuts[key].append((topic_name, binding_name))

        # Check for collisions within this category
        for key, bindings in category_shortcuts.items():
            if len(bindings) > 1:
                collisions.append({
                    'category': category_name,
                    'shortcut': key,
                    'actions': bindings
                })

    return collisions


def backup_xml(xml_path):
    """
    Create a timestamped backup of the XML file.

    Args:
        xml_path (Path): Path to XML file

    Returns:
        Path: Path to backup file
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = xml_path.parent / f"{xml_path.name}.backup.{timestamp}"
    shutil.copy2(xml_path, backup_path)
    return backup_path


def apply_changes_to_xml(xml_path, changes, dry_run=False, create_backup=True):
    """
    Apply changes to the XML file.

    Args:
        xml_path (Path): Path to XML file
        changes (list): List of changes to apply
        dry_run (bool): If True, don't actually write changes
        create_backup (bool): If True, create backup before writing

    Returns:
        bool: True if successful
    """
    if not changes:
        print("No changes to apply.")
        return True

    # Parse XML
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"Error: Failed to parse XML file: {xml_path}", file=sys.stderr)
        print(f"XML Parse Error: {e}", file=sys.stderr)
        return False

    # Create backup before making changes
    if create_backup and not dry_run:
        backup_path = backup_xml(xml_path)
        print(f"Created backup: {backup_path}")

    # Apply each change
    changes_applied = 0
    for change in changes:
        if change['type'] == 'warning_new_action':
            print(f"Warning: New action found in markdown (not in original mapping): "
                  f"{change['category']} > {change['topic']} > {change['binding']}")
            continue

        # Find the element using a simplified approach
        # Since XPath with predicates can be complex, we'll iterate and match
        category_name = change['category']
        topic_name = change['topic']
        binding_name = change['binding']

        # Find matching KeyBinding element
        found = False
        for category_elem in root.findall('.//Category'):
            identifier_elem = category_elem.find('Identifier')
            if identifier_elem is not None and identifier_elem.text == category_name:
                for kb_elem in category_elem.findall('.//KeyBinding'):
                    topic_elem = kb_elem.find('Topic')
                    binding_elem = kb_elem.find('Binding')

                    if (topic_elem is not None and topic_elem.text == topic_name and
                        binding_elem is not None and binding_elem.text == binding_name):

                        # Found the element - now modify it
                        key_elem = kb_elem.find('Key')

                        if change['new_key'] is None:
                            # Remove key (newly unbound)
                            if key_elem is not None:
                                kb_elem.remove(key_elem)
                                print(f"  {'[DRY RUN] ' if dry_run else ''}Removed: "
                                      f"{category_name} > {topic_name} > {binding_name}")
                                changes_applied += 1
                        else:
                            # Add or modify key
                            if key_elem is None:
                                # Add new Key element
                                key_elem = ET.SubElement(kb_elem, 'Key')
                                key_elem.text = change['new_key']
                                print(f"  {'[DRY RUN] ' if dry_run else ''}Added: "
                                      f"{category_name} > {topic_name} > {binding_name} = {change['new_key']}")
                            else:
                                # Modify existing Key element
                                print(f"  {'[DRY RUN] ' if dry_run else ''}Changed: "
                                      f"{category_name} > {topic_name} > {binding_name}")
                                print(f"    From: {change['old_key']}")
                                print(f"    To:   {change['new_key']}")
                                key_elem.text = change['new_key']
                            changes_applied += 1

                        found = True
                        break

                if found:
                    break

        if not found:
            print(f"Warning: Could not find binding in XML: "
                  f"{category_name} > {topic_name} > {binding_name}")

    # Write changes
    if not dry_run:
        try:
            # Write with XML declaration
            tree.write(xml_path, encoding='UTF-8', xml_declaration=True)
            print(f"\nApplied {changes_applied} changes to: {xml_path}")
        except Exception as e:
            print(f"Error: Failed to write XML file: {e}", file=sys.stderr)
            return False
    else:
        print(f"\n[DRY RUN] Would apply {changes_applied} changes")

    return True


def verify_changes(xml_path, expected_changes):
    """
    Verify that changes were actually applied to the XML.

    Args:
        xml_path (Path): Path to XML file
        expected_changes (list): List of expected changes

    Returns:
        bool: True if all changes verified successfully
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except ET.ParseError as e:
        print(f"Error: Failed to parse XML for verification: {e}", file=sys.stderr)
        return False

    all_verified = True

    for change in expected_changes:
        if change['type'] == 'warning_new_action':
            continue

        category_name = change['category']
        topic_name = change['topic']
        binding_name = change['binding']
        expected_key = change['new_key']

        # Find the element
        found = False
        for category_elem in root.findall('.//Category'):
            identifier_elem = category_elem.find('Identifier')
            if identifier_elem is not None and identifier_elem.text == category_name:
                for kb_elem in category_elem.findall('.//KeyBinding'):
                    topic_elem = kb_elem.find('Topic')
                    binding_elem = kb_elem.find('Binding')

                    if (topic_elem is not None and topic_elem.text == topic_name and
                        binding_elem is not None and binding_elem.text == binding_name):

                        key_elem = kb_elem.find('Key')
                        actual_key = key_elem.text if key_elem is not None else None

                        if actual_key != expected_key:
                            print(f"Verification failed: {category_name} > {topic_name} > {binding_name}")
                            print(f"  Expected: {expected_key}")
                            print(f"  Actual:   {actual_key}")
                            all_verified = False
                        else:
                            found = True
                        break
                if found:
                    break

    return all_verified


def main():
    """Main entry point for the import script."""
    parser = argparse.ArgumentParser(
        description="Import modified Markdown keybindings back to Renoise XML",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--markdown',
        help='Path to modified markdown file (default: ./output/renoise-shortcuts.md)',
        default='./output/renoise-shortcuts.md'
    )
    parser.add_argument(
        '--mapping',
        help='Path to mapping file (default: ./output/renoise-shortcuts.mapping.json)',
        default='./output/renoise-shortcuts.mapping.json'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show changes without actually writing to XML'
    )
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Skip creating backup before writing (not recommended)'
    )
    parser.add_argument(
        '--no-verify',
        action='store_true',
        help='Skip verification step after writing'
    )

    args = parser.parse_args()

    # Check that files exist
    markdown_path = Path(args.markdown)
    mapping_path = Path(args.mapping)

    if not markdown_path.exists():
        print(f"Error: Markdown file not found: {markdown_path}", file=sys.stderr)
        print("Run 'python export.py' first to generate the markdown file.", file=sys.stderr)
        sys.exit(1)

    if not mapping_path.exists():
        print(f"Error: Mapping file not found: {mapping_path}", file=sys.stderr)
        print("Run 'python export.py' first to generate the mapping file.", file=sys.stderr)
        sys.exit(1)

    # Load files
    print(f"Loading mapping: {mapping_path}")
    mapping = load_mapping(mapping_path)

    print(f"Parsing markdown: {markdown_path}")
    parsed_markdown = parse_markdown(markdown_path)

    # Check for collisions in the modified markdown
    print("\nChecking for keyboard shortcut collisions...")
    collisions = detect_import_collisions(parsed_markdown)

    if collisions:
        print(f"\n❌ Error: Found {len(collisions)} keyboard shortcut collision(s) within categories!", file=sys.stderr)
        print("The same shortcut cannot be used for multiple actions in the same category.\n", file=sys.stderr)

        for collision in collisions:
            print(f"  {collision['shortcut']} in {collision['category']}:", file=sys.stderr)
            for topic, binding in collision['actions']:
                print(f"    - {topic} > {binding}", file=sys.stderr)

        print("\nPlease fix these collisions in the markdown file before importing.", file=sys.stderr)
        print("Each shortcut must be unique within its category.", file=sys.stderr)
        sys.exit(1)

    print("No collisions detected ✓")

    # Get XML path from mapping
    xml_path = Path(mapping['xml_path'])
    if not xml_path.exists():
        print(f"Error: XML file not found: {xml_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Target XML: {xml_path}")

    # Detect changes
    print("\nDetecting changes...")
    changes = detect_changes(parsed_markdown, mapping)

    if not changes:
        print("No changes detected between markdown and mapping.")
        return

    print(f"Found {len(changes)} changes:\n")

    # Apply changes
    success = apply_changes_to_xml(
        xml_path,
        changes,
        dry_run=args.dry_run,
        create_backup=not args.no_backup
    )

    if not success:
        sys.exit(1)

    # Verify changes (unless dry-run or no-verify)
    if not args.dry_run and not args.no_verify:
        print("\nVerifying changes...")
        if verify_changes(xml_path, changes):
            print("All changes verified successfully!")
        else:
            print("Warning: Some changes could not be verified.", file=sys.stderr)

    if args.dry_run:
        print("\nDry run complete. No changes were written.")
    else:
        print("\nImport complete!")
        print("\nNext steps:")
        print("  1. Restart Renoise to load the new keybindings")
        print("  2. Run 'python export.py' to re-export and verify the changes")


if __name__ == '__main__':
    main()
