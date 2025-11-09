#!/usr/bin/env python3
"""
Setup script for Jira integration.
This script will:
1. Test your Jira credentials
2. Create the PRISM project if it doesn't exist
3. Create some dummy stories for testing
"""

from dotenv import load_dotenv
from pathlib import Path
import requests
from requests.auth import HTTPBasicAuth
import os
import json
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Load environment variables from .env file in root directory
load_dotenv(dotenv_path=Path(__file__).parent.parent.parent / '.env')

base_url = os.environ.get('JIRA_BASE_URL')
email = os.environ.get('JIRA_EMAIL')
token = os.environ.get('JIRA_API_TOKEN')

if not all([base_url, email, token]):
    print("❌ Missing Jira credentials in .env file")
    print("\nPlease set:")
    print("  JIRA_BASE_URL=https://your-instance.atlassian.net")
    print("  JIRA_EMAIL=your-email@example.com")
    print("  JIRA_API_TOKEN=your-api-token")
    print("\nTo generate an API token:")
    print("  1. Go to https://id.atlassian.com/manage-profile/security/api-tokens")
    print("  2. Click 'Create API token'")
    print("  3. Copy the token and paste it in .env")
    exit(1)

print("=" * 70)
print("JIRA SETUP SCRIPT")
print("=" * 70)
print(f"\nJira Instance: {base_url}")
print(f"Email: {email}")

# Step 1: Test authentication
print("\n[1/4] Testing authentication...")
resp = requests.get(
    f'{base_url}/rest/api/3/myself',
    headers={'Accept': 'application/json'},
    auth=HTTPBasicAuth(email, token),
    verify=False
)

if resp.status_code != 200:
    print(f"❌ Authentication failed (Status: {resp.status_code})")
    print(f"   Response: {resp.text}")
    print("\nPlease check your credentials and try again.")
    print("\nTo generate a new API token:")
    print("  1. Go to https://id.atlassian.com/manage-profile/security/api-tokens")
    print("  2. Click 'Create API token'")
    print("  3. Copy the token and update JIRA_API_TOKEN in .env")
    exit(1)

user = resp.json()
account_id = user.get('accountId')
print(f"✅ Authentication successful!")
print(f"   Display Name: {user.get('displayName')}")
print(f"   Account ID: {account_id}")

# Step 2: Check if PRISM project exists
print("\n[2/4] Checking for PRISM project...")
resp = requests.get(
    f'{base_url}/rest/api/3/project/PRISM',
    headers={'Accept': 'application/json'},
    auth=HTTPBasicAuth(email, token),
    verify=False
)

project_exists = resp.status_code == 200

if project_exists:
    print("✅ PRISM project already exists")
    project = resp.json()
else:
    print("ℹ️  PRISM project not found, creating it...")
    
    # Create the project
    payload = {
        'key': 'PRISM',
        'name': 'PrisM - AI Product Management',
        'projectTypeKey': 'software',
        'projectTemplateKey': 'com.pyxis.greenhopper.jira:gh-simplified-agility-scrum',
        'description': 'AI-powered Product Management workflows and automation',
        'leadAccountId': account_id,
        'assigneeType': 'PROJECT_LEAD'
    }
    
    resp = requests.post(
        f'{base_url}/rest/api/3/project',
        headers={
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        },
        auth=HTTPBasicAuth(email, token),
        data=json.dumps(payload),
        verify=False
    )
    
    if resp.status_code in [200, 201]:
        project = resp.json()
        print(f"✅ Project created successfully!")
        print(f"   Key: {project.get('key')}")
        print(f"   ID: {project.get('id')}")
    else:
        print(f"❌ Failed to create project (Status: {resp.status_code})")
        print(f"   Response: {resp.text}")
        print("\nNote: You may need to create the project manually at:")
        print(f"   {base_url}/secure/BrowseProjects.jspa")
        exit(1)

# Step 3: Get project details
print("\n[3/4] Fetching project details...")
resp = requests.get(
    f'{base_url}/rest/api/3/project/PRISM',
    headers={'Accept': 'application/json'},
    auth=HTTPBasicAuth(email, token),
    verify=False
)

if resp.status_code == 200:
    project = resp.json()
    print(f"✅ Project: {project.get('name')}")
    print(f"   Key: {project.get('key')}")
    print(f"   URL: {base_url}/browse/{project.get('key')}")
else:
    print(f"❌ Failed to fetch project (Status: {resp.status_code})")
    exit(1)

# Step 4: Create dummy stories
print("\n[4/4] Creating dummy stories for testing...")

dummy_stories = [
    {
        "summary": "Implement user authentication system",
        "description": "Create a secure authentication system with login, logout, and session management."
    },
    {
        "summary": "Add dark mode toggle",
        "description": "Users should be able to switch between light and dark themes for better accessibility."
    },
    {
        "summary": "Integrate Slack notifications",
        "description": "Send real-time notifications to Slack when important events occur in the system."
    },
    {
        "summary": "Build analytics dashboard",
        "description": "Create a comprehensive dashboard showing key metrics and insights."
    },
    {
        "summary": "Implement export to PDF feature",
        "description": "Allow users to export reports and data as PDF documents."
    }
]

created_count = 0
for story in dummy_stories:
    # Create ADF description
    description_adf = {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {"type": "text", "text": story["description"]}
                ]
            }
        ]
    }
    
    payload = {
        "fields": {
            "project": {"key": "PRISM"},
            "summary": story["summary"],
            "description": description_adf,
            "issuetype": {"name": "Story"}
        }
    }
    
    resp = requests.post(
        f'{base_url}/rest/api/3/issue',
        headers={
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        },
        auth=HTTPBasicAuth(email, token),
        data=json.dumps(payload),
        verify=False
    )
    
    if resp.status_code in [200, 201]:
        issue = resp.json()
        created_count += 1
        print(f"  ✅ Created: {issue.get('key')} - {story['summary']}")
    else:
        print(f"  ⚠️  Failed to create story: {story['summary']}")
        print(f"     Status: {resp.status_code}, Response: {resp.text[:100]}")

print(f"\n✅ Created {created_count}/{len(dummy_stories)} dummy stories")

print("\n" + "=" * 70)
print("SETUP COMPLETE!")
print("=" * 70)
print(f"\nYour PRISM project is ready at:")
print(f"  {base_url}/browse/PRISM")
print(f"\nYou can now run the workflow tests with:")
print(f"  python test_api_workflow.py")
print("=" * 70)
