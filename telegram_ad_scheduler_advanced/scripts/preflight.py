import sys
import shutil
import multiprocessing
import os

def check_resources():
    # RAM check is handled in bash, CPU checking here
    cores = multiprocessing.cpu_count()
    print(f"Checking hardware constraints: CPU Cores = {cores}")
    if cores < 1:
        print("❌ System requires at least 1 core.")
        return False
    return True

def check_disk_space():
    total, used, free = shutil.disk_usage("/")
    free_gb = free / (1024**3)
    print(f"Checking disk storage boundaries: Free space = {free_gb:.2f} GB")
    if free_gb < 5:
        print("❌ System requires at least 5GB of free space for database files and media caches.")
        return False
    return True

if __name__ == "__main__":
    if check_resources() and check_disk_space():
        print("✓ Preflight diagnostics passed successfully.")
        sys.exit(0)
    else:
        print("❌ Preflight check discovered critical issues.")
        sys.exit(1)
