import random

input_file = "train.jsonl"
train_file = "crypto_messages_N77_train.jsonl"
valid_file = "crypto_messages_N77_valid.jsonl"

# Read all lines
with open(input_file) as f:
    lines = f.readlines()

# Shuffle for randomness
random.seed(42)
random.shuffle(lines)

# Compute split index (90% train, 10% valid)
split_idx = int(len(lines) * 0.9)

train_lines = lines[:split_idx]
valid_lines = lines[split_idx:]

# Write files
with open(train_file, "w") as f:
    f.writelines(train_lines)

with open(valid_file, "w") as f:
    f.writelines(valid_lines)

print(f"Total lines: {len(lines)}")
print(f"Train: {len(train_lines)} → {train_file}")
print(f"Valid: {len(valid_lines)} → {valid_file}")
