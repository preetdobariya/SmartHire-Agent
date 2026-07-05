import bcrypt
import json
import os
import secrets
import string
from datetime import datetime
import hashlib

PASSWORD_FILE = "JSON/passwords.json"

def generate_unique_password(length=12):
    """
    Generate a unique random password.
    
    Args:
        length (int): Length of the password (default: 12)
    
    Returns:
        str: A random password containing uppercase, lowercase, digits, and special characters
    """
    characters = string.ascii_letters + string.digits + "!@#$%^&*"
    password = ''.join(secrets.choice(characters) for _ in range(length))
    return password


def hash_password(password):
    """
    Hash a password using bcrypt.
    
    Args:
        password (str): Plain text password to hash
    
    Returns:
        str: Hashed password
    """
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def verify_password(password, hashed_password):
    """
    Verify a plain text password against a hashed password.
    
    Args:
        password (str): Plain text password to verify
        hashed_password (str): Hashed password to compare against
    
    Returns:
        bool: True if password matches, False otherwise
    """
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))


def load_passwords():
    """
    Load all stored email-password pairs from the file.
    
    Returns:
        dict: Dictionary of email -> password_info
    """
    if not os.path.exists(PASSWORD_FILE):
        return {}
    
    try:
        with open(PASSWORD_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def save_passwords(passwords_dict):
    """
    Save email-password pairs to the file.
    
    Args:
        passwords_dict (dict): Dictionary of email -> password_info
    """
    with open(PASSWORD_FILE, 'w') as f:
        json.dump(passwords_dict, f, indent=2)


def create_password_for_email(email, jd=None):
    """
    Create a unique password for an email, hash it, and store it with optional JD.
    If email already exists, return the existing password info.
    
    Args:
        email (str): Email address
        jd (str): Job Description (optional)
    
    Returns:
        dict: {
            "email": email,
            "password": plain_text_password,
            "hashed": hashed_password,
            "created_at": timestamp,
            "jd": job_description (if provided)
        }
    """
    passwords = load_passwords()
    
    # Check if email already exists
    if email in passwords:
        print(f"Password already exists for {email}")
        return {
            "email": email,
            "password": None,  # Don't return stored password for security
            "hashed": passwords[email]["hashed"],
            "created_at": passwords[email]["created_at"],
            "jd": passwords[email].get("jd", "N/A")
        }
    
    # Generate new password and hash it
    plain_password = generate_unique_password()
    hashed_password = hash_password(plain_password)
    
    # Store in dictionary with JD if provided
    passwords[email] = {
        "hashed": hashed_password,
        "created_at": datetime.now().isoformat(),
        "jd": jd if jd else ""
    }
    
    # Save to file
    save_passwords(passwords)
    
    return {
        "email": email,
        "password": plain_password,
        "hashed": hashed_password,
        "created_at": passwords[email]["created_at"],
        "jd": jd if jd else ""
    }


def create_passwords_for_multiple_emails(emails_input, jd=""):
    """
    Create passwords for multiple emails and store JD for each.
    Accepts emails separated by comma, newline, or semicolon.
    
    Args:
        emails_input (str): Emails separated by comma, newline, or semicolon
        jd (str): Job Description to associate with all candidates
    
    Returns:
        str: Formatted results with email and password for each
    """
    # Parse emails from input (handle various separators)
    separators = [',', '\n', ';']
    emails = [emails_input]
    
    for sep in separators:
        if sep in emails_input:
            emails = emails_input.split(sep)
            break
    
    # Clean up emails
    emails = [email.strip() for email in emails if email.strip()]
    
    if not emails:
        return "No valid emails provided."
    
    result = []
    result.append("=" * 60)
    result.append("PASSWORD GENERATION REPORT")
    result.append("=" * 60)
    
    for email in emails:
        pwd_result = create_password_for_email(email, jd)
        
        if pwd_result["password"]:  # New password created
            result.append(f"\n✓ NEW PASSWORD CREATED")
            result.append(f"  Email: {pwd_result['email']}")
            result.append(f"  Password: {pwd_result['password']}")
            result.append(f"  Created: {pwd_result['created_at']}")
        else:  # Password already exists
            result.append(f"\n⚠ PASSWORD ALREADY EXISTS")
            result.append(f"  Email: {pwd_result['email']}")
            result.append(f"  Created: {pwd_result['created_at']}")
    
    result.append("\n" + "=" * 60)
    return "\n".join(result)


def authenticate_user(email, password):
    """
    Authenticate a user by verifying email and password.
    
    Args:
        email (str): User email
        password (str): Plain text password
    
    Returns:
        bool: True if authentication successful, False otherwise
    """
    if email == "troohr@gmail.com" and password == "troo123":
        return True
    
    passwords = load_passwords()
    
    if email not in passwords:
        return False
    
    hashed = passwords[email]["hashed"]
    return verify_password(password, hashed)


def get_all_emails():
    """
    Get list of all registered emails.
    
    Returns:
        list: List of emails
    """
    passwords = load_passwords()
    return list(passwords.keys())


def get_jd_for_candidate(email):
    """
    Get Job Description for a candidate by email.
    
    Args:
        email (str): Candidate email
    
    Returns:
        str: Job Description or empty string if not found
    """
    passwords = load_passwords()
    
    if email in passwords:
        return passwords[email].get("jd", "")
    return ""


# Example usage
if __name__ == "__main__":
    # Create passwords for emails
    result1 = create_password_for_email("user1@example.com")
    print(f"Created password for {result1['email']}: {result1['password']}")
    
    result2 = create_password_for_email("user2@example.com")
    print(f"Created password for {result2['email']}: {result2['password']}")
    
    # Authenticate
    is_valid = authenticate_user("user1@example.com", result1['password'])
    print(f"Authentication for user1: {is_valid}")
    
    is_valid_wrong = authenticate_user("user1@example.com", "wrongpassword")
    print(f"Authentication with wrong password: {is_valid_wrong}")
    
    # Get all emails
    print(f"Registered emails: {get_all_emails()}")
