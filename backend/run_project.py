import sys

from app.agents import run_project

goal = " ".join(sys.argv[1:]) or input("Project for the team: ")
result = run_project(goal)
print("\n" + result["final"])
print("\nFull team conversation saved to:", result["log_file"])
