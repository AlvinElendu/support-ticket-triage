# support-ticket-triage

A small Python tool that uses the OpenAI API to sort customer support tickets. For each ticket it picks a category and priority, and drafts a reply.

## How it works
1. Reads tickets from `tickets.csv`
2. Sends each one to the OpenAI API and gets back a structured answer
3. Retries rate limits, timeouts, and server errors, and logs them to `triage.log`
4. Saves results to a SQLite database
5. Compares the answers with my own labels and prints the accuracy

## Run it
```
pip install -r requirements.txt
```
Create a `.env` file containing `OPENAI_API_KEY=your-key`, then run:
```
python triage.py
python -m pytest
```

## Results
On 10 sample tickets I wrote and labelled: 80% category accuracy and 80% priority accuracy. This is a small sample, so treat it as a first check.

## What I learned
My first run scored 30%. Most of the errors came from badly formatted CSV rows, not the model. Fixing the file raised the score to 80%.

## Next steps
- Check for bad CSV rows before calling the API
- Add a rule for tickets with two problems
- Test on more tickets

Built with AI-assisted coding.
