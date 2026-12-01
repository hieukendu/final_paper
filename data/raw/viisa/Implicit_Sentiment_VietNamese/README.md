
IMPLICIT SENTIMENT ANALYSIS VIETNAMESE PIPELINE
===============================================

This program analyzes implicit sentiment sentences in Vietnamese texts using multiple prompting methods and user-specified OpenAI  models.


---------------------
INPUTS AND PARAMETERS
---------------------
1. CSV input file:
   - Path: specified in `input_data_path` (default: /content/Implicit_Sentiment.csv)
   - Must include a column with the texts to be analyzed.

2. OpenAI models:
   - You will enter the list of model names as a single string.
   - Example input: `gpt-3.5-turbo gpt-4 gpt-4o`
   - Each model name must be space-separated.

3. Prompting methods:
   The program uses 5 fixed sentiment prompting techniques:
   - Method 1: Zero-shot role-playing
   - Method 2: Few-shot Chain-of-Thought (Cot)
   - Method 3: Few-shot CoT with selected samples
   - Method 4: Plan-and-Solve
   - Method 5: Self-adaptive prompting (COSP)

---------------------
HOW IT WORKS
---------------------
- For each model in your input list, the program applies all 5 prompting methods.
- For each model-method combination, it generates an output file with sentiment predictions.
- Output file format: `pp{method_index}_{model_index}_output.csv`
  - Example: `pp3_2_output.csv` = predictions from method 3 using the 2nd model.

- The output files will be saved in the working directory.

---------------------
OUTPUT COLUMNS
---------------------
Each output CSV contains:
- Original input sentence(s)
- Predicted implicit sentiment: `Positive` or `Negative`
- (Optional) Intermediate reasoning/rationale if available

---------------------
USAGE
---------------------
1. Open the script file (main.py).
2. Edit the `my_app_api_key` variable with your OpenAI API key.
3. Run the script and enter model names when prompted.
4. Wait for processing to complete.
5. Check the working directory for all output CSV files.

---------------------
EXAMPLE
---------------------
If you input:
    gpt-3.5-turbo gpt-4

The script will run:
    5 methods × 2 models = 10 outputs

You will get:
    pp1_1_output.csv
    pp2_1_output.csv
    ...
    pp5_2_output.csv

---------------------
NOTES
---------------------
- Method 5 (COSP) takes more time as it involves multiple reasoning paths and demo selection.
- If the input file is large, processing may take longer and incur API costs.
- Ensure you have internet access and the correct API key.

---------------------
CONTACT
---------------------
Author: [Luu Gia Huy]
Email: [luugiahuy8525@gmail.com]
