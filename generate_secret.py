#!/usr/bin/env python3
"""
Generate a secure random SECRET_KEY for production deployment
"""
import secrets

if __name__ == "__main__":
    secret_key = secrets.token_urlsafe(32)
    print("=" * 70)
    print("  SECRET_KEY для Vercel Environment Variables")
    print("=" * 70)
    print()
    print(f"SECRET_KEY={secret_key}")
    print()
    print("Скопируйте эту строку и добавьте в Vercel Dashboard:")
    print("Project Settings → Environment Variables → Add New")
    print("=" * 70)
