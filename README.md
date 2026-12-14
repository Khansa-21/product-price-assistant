# Product Price Assistant

A small Python CLI that answers product-price questions using Google Gemini and one AI function. The function reads prices from `products.json`, so the model does not guess them.

## Requirements

- Python 3.9 or later
- A Google Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Setup

Install the dependency:

```bash
python -m pip install -r requirements.txt
```

Set `GEMINI_API_KEY` in your terminal. The project uses Google's OpenAI-compatible API endpoint; do not add the key to source files.

PowerShell:

```powershell
$env:GEMINI_API_KEY = "your-api-key"
```

macOS or Linux:

```bash
export GEMINI_API_KEY="your-api-key"
```

The Gemini API has a limited free tier for selected models. Check [current pricing and free-tier limits](https://ai.google.dev/gemini-api/docs/pricing) before use.

## Run

```bash
python product_assistant.py "How much is the desk lamp?"
```

Edit `products.json` to add or change products. Each entry has a `name`, numeric `price`, and `currency`.

## Tool-use loop

1. **Prepare the conversation.** The script sends the user's question and an instruction that tells the model not to guess prices.
2. **Describe the available tool.** `TOOLS` defines the function name, purpose, and required `product_name` argument. `tool_choice="auto"` lets the model decide whether to call it.
3. **Receive a tool request.** The model's response may include the function name and JSON arguments. The model requests the function, but the script is responsible for executing it.
4. **Run the local function.** The script checks the requested function and calls `lookup_product_price`, which reads the local catalog and returns a matching price or a not-found result.
5. **Send the result back.** The script adds the result as a tool message with the matching `tool_call_id`, linking it to the request.
6. **Return the final answer.** The script sends the updated conversation back to the model. It repeats the request and execution steps if needed, then prints the model's final response.

## Tests

Run the offline catalog and mocked tool-loop tests from this directory. They do
not make Gemini API requests or require an API key:

```bash
python -m unittest
```

## Publish on GitHub

Before publishing, confirm that `GEMINI_API_KEY` is not present in any file or
commit. The `.gitignore` excludes local environment files and Python caches.

1. Create an empty repository on GitHub (do not initialize it with a README).
2. From this project directory, replace `<YOUR-USERNAME>` below with your GitHub
   username and run:

```powershell
git init
git add .
git commit -m "Complete tool-using product assistant"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/product-price-assistant.git
git push -u origin main
```

3. Open the repository page and confirm the README and source files are visible.
4. Run the program locally with your API key before describing a live API demo.
   The automated tests mock the model, so they verify the tool loop without
   proving that a Gemini API request succeeds for your account.
