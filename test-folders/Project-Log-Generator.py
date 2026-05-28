import os

def create_project_structure():
    base_dir = "EcoMonitor_Logs"
    os.makedirs(base_dir, exist_ok=True)
    for i in range(1, 6):
        with open(f"{base_dir}/log_day_{i}.txt", "w") as f:
            f.write(f"EcoMonitor Log Day {i}: All systems normal.\n")
    print("Project log structure created.")

if __name__ == "__main__":
    create_project_structure()
