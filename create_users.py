#!/usr/bin/env python3
"""
Create initial admin and user accounts using API
"""

import requests
import json


def create_users():
    """Create admin and test user accounts via API"""

    base_url = "http://localhost:8001"

    # Users to create
    users = [
        {
            "email": "admin@ted-monitor.com",
            "username": "admin",
            "password": "admin123",
            "role": "Admin"
        },
        {
            "email": "user@ted-monitor.com",
            "username": "testuser",
            "password": "user123",
            "role": "User"
        }
    ]

    print("=" * 60)
    print("CREATING USER ACCOUNTS")
    print("=" * 60)
    print()

    for user_data in users:
        try:
            # Register user
            response = requests.post(
                f"{base_url}/api/auth/register",
                json={
                    "email": user_data["email"],
                    "username": user_data["username"],
                    "password": user_data["password"]
                },
                timeout=10
            )

            if response.status_code in [200, 201]:
                print(f"✅ {user_data['role']} account created successfully!")
                print(f"   Email: {user_data['email']}")
                print(f"   Username: {user_data['username']}")
                print(f"   Password: {user_data['password']}")
                print()
            elif response.status_code == 400:
                error = response.json()
                if "already registered" in error.get("detail", "").lower():
                    print(f"ℹ️  {user_data['role']} account already exists")
                    print(f"   Username: {user_data['username']}")
                    print(f"   Password: {user_data['password']}")
                    print()
                else:
                    print(f"❌ Error creating {user_data['role']}: {error.get('detail', 'Unknown error')}")
                    print()
            else:
                print(f"❌ Error creating {user_data['role']}: HTTP {response.status_code}")
                print()

        except requests.exceptions.ConnectionError:
            print(f"❌ Cannot connect to server at {base_url}")
            print("   Make sure the SaaS platform is running!")
            print()
            return
        except Exception as e:
            print(f"❌ Error creating {user_data['role']}: {e}")
            print()

    print("=" * 60)
    print("LOGIN CREDENTIALS")
    print("=" * 60)
    print()
    print("🔐 Admin Account:")
    print("   URL: http://localhost:8001")
    print("   Username: admin")
    print("   Password: admin123")
    print("   Email: admin@ted-monitor.com")
    print()
    print("👤 Test User Account:")
    print("   URL: http://localhost:8001")
    print("   Username: testuser")
    print("   Password: user123")
    print("   Email: user@ted-monitor.com")
    print()
    print("=" * 60)


if __name__ == "__main__":
    create_users()
