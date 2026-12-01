from pathlib import Path

def main():
    print(str(Path.cwd))
    print(Path(__file__).parent.parent)
    print("Hello from pentapulse!")


if __name__ == "__main__":
    main()
