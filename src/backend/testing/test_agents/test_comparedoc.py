#!/usr/bin/env python3
"""
Test script to check actual query responses from DocumentComparisonTool
"""

import sys
import os
import json
from flask import Flask

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import the tool
from src.backend.functional_blocks.workflows.singleagent.react.tools import DocumentComparisonTool, GetDocumentComparisonQuery

def test_query_with_flask_context(tool, query_text):
    """Test a query with proper Flask context."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    
    with app.app_context():
        try:
            result = tool._run(user_query=query_text)
            
            # Parse the response
            if hasattr(result, 'get_json'):
                response_data = result.get_json()
            else:
                response_data = json.loads(result.data.decode('utf-8'))
            
            return {
                'success': True,
                'response': response_data,
                'error': None
            }
        except Exception as e:
            return {
                'success': False,
                'response': None,
                'error': str(e)
            }

def print_query_result(query_text, result):
    """Pretty print the query result."""
    print(f"\n{'='*60}")
    print(f"🔍 Query: {query_text}")
    print('='*60)
    
    if result['success']:
        response = result['response']
        print(f"✅ Status: {response.get('status', 'N/A')}")
        print(f"🔧 Command: {response.get('command', 'N/A')}")
        print(f"💬 Message: {response.get('message', 'N/A')}")
        
        # Print full JSON response (formatted)
        print(f"\n📋 Full JSON Response:")
        print(json.dumps(response, indent=2, ensure_ascii=False))
    else:
        print(f"❌ Error: {result['error']}")

def main():
    """Main function to test various queries."""
    print("🧪 DocumentComparisonTool Query Response Checker")
    print("=" * 60)
    
    # Create tool instance
    try:
        tool = DocumentComparisonTool()
        print("✅ Tool created successfully")
        print(f"   - Name: {tool.name}")
        print(f"   - Description: {tool.description}")
    except Exception as e:
        print(f"❌ Failed to create tool: {e}")
        return 1
    
    # Test queries
    test_queries = [
        "Compare document A with document B",
        "What are the differences between these two files?",
        "Find changes between version 1 and version 2",
        "",  # Empty query
        None,  # None query
        "Compare financial reports Q1 vs Q2 and highlight key changes",
        "Analyze document differences with detailed explanation",
        "Compare PDF documents for regulatory compliance",
        "Document comparison with émotions and 中文",  # Unicode test
        " ",  # Whitespace only
    ]
    
    print(f"\n🚀 Testing {len(test_queries)} different queries...")
    
    success_count = 0
    
    for i, query in enumerate(test_queries, 1):
        query_display = repr(query) if query is None or query == "" or query.strip() == "" else query
        print(f"\n[{i}/{len(test_queries)}] Testing query: {query_display}")
        
        result = test_query_with_flask_context(tool, query)
        print_query_result(query_display, result)
        
        if result['success']:
            success_count += 1
    
    # Summary
    print(f"\n{'='*60}")
    print(f"📊 Summary: {success_count}/{len(test_queries)} queries successful")
    print('='*60)
    
    if success_count == len(test_queries):
        print("🎉 All queries processed successfully!")
    elif success_count > 0:
        print("⚠️  Some queries processed successfully")
    else:
        print("❌ No queries processed successfully")
    
    return 0 if success_count > 0 else 1

def test_specific_query(query_text):
    """Test a specific query interactively."""
    print(f"🧪 Testing specific query: {query_text}")
    print("=" * 60)
    
    tool = DocumentComparisonTool()
    result = test_query_with_flask_context(tool, query_text)
    print_query_result(query_text, result)
    
    return result

def interactive_mode():
    """Interactive mode for testing custom queries."""
    print("🔧 Interactive Query Testing Mode")
    print("=" * 60)
    print("Type your queries to test the DocumentComparisonTool response.")
    print("Type 'quit', 'exit', or 'q' to stop.")
    print()
    
    tool = DocumentComparisonTool()
    
    while True:
        try:
            query = input("Enter your query: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not query:
                print("⚠️  Empty query - testing empty string...")
                query = ""
            
            result = test_query_with_flask_context(tool, query)
            print_query_result(query if query else '""', result)
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "interactive":
            interactive_mode()
        elif sys.argv[1] == "test":
            if len(sys.argv) > 2:
                # Test specific query
                query = " ".join(sys.argv[2:])
                result = test_specific_query(query)
                sys.exit(0 if result['success'] else 1)
            else:
                print("Usage: python test_query_responses.py test 'your query here'")
                sys.exit(1)
        else:
            print("Usage:")
            print("  python test_comparedoc.py                    # Run all test queries")
            print("  python test_comparedoc.py interactive        # Interactive mode")  
            print("  python test_comparedoc.py test 'query here'  # Test specific query")
            sys.exit(1)
    else:
        # Run main test suite
        exit_code = main()
        sys.exit(exit_code)