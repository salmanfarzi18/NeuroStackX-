import os
import glob
import re

def harden_file(filepath):
    with open(filepath, 'r') as f:
        content = f.read()

    new_content = []
    lines = content.split('\n')
    i = 0
    modified = False
    while i < len(lines):
        line = lines[i]
        if 'client.post(' in line and 'login' in line:
            new_content.append(line)
            j = i + 1
            while j < len(lines) and 'access_token' not in lines[j] and j < i + 5:
                new_content.append(lines[j])
                j += 1
            
            if j < len(lines) and 'access_token' in lines[j]:
                indent = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
                var_name = line.split('=')[0].strip() # "resp" or "response"
                
                harden_code = f"""{indent}print(f"Login Status Code: {{{var_name}.status_code}}")
{indent}print(f"Login Response: {{{var_name}.json()}}")
{indent}if {var_name}.status_code != 200 or "access_token" not in {var_name}.json():
{indent}    raise Exception(f"Login Failed: Did not receive access_token. Status: {{{var_name}.status_code}} Response: {{{var_name}.json()}}")
{indent}token = {var_name}.json()["access_token"]"""
                
                new_content.extend(harden_code.split('\n'))
                i = j
                modified = True
        elif 'requests.post' in line and 'login' in line:
            new_content.append(line)
            j = i + 1
            while j < len(lines) and 'access_token' not in lines[j] and j < i + 5:
                new_content.append(lines[j])
                j += 1
            
            if j < len(lines) and 'access_token' in lines[j]:
                indent = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
                var_name = line.split('=')[0].strip() # "resp" or "response"
                
                harden_code = f"""{indent}print(f"Login Status Code: {{{var_name}.status_code}}")
{indent}print(f"Login Response: {{{var_name}.json()}}")
{indent}if {var_name}.status_code != 200 or "access_token" not in {var_name}.json():
{indent}    raise Exception(f"Login Failed: Did not receive access_token. Status: {{{var_name}.status_code}} Response: {{{var_name}.json()}}")
{indent}token = {var_name}.json()["access_token"]"""
                
                new_content.extend(harden_code.split('\n'))
                i = j
                modified = True
        else:
            new_content.append(line)
        i += 1
        
    if modified:
        with open(filepath, 'w') as f:
            f.write('\n'.join(new_content))
        print(f"Hardened {filepath}")

for file in glob.glob("test_*.py"):
    harden_file(file)
