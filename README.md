# Climate Pledge Specificity

Reads sustainability/TCFD report PDFs, finds environmental commitment sentences, labels each specific or vague, explains why, and rates each report 0-100.

## Run

Install Dependencies 

`pip install -r requirements.txt`

### Web
    `cd frontend && npm install && npm run build && cd ..`
    `python scripts/run_app.py`
    

### OR
###
 ## Command Line Only
`python scripts/analyze.py`

## What the app does
This application that can be run as a web page or simply through the CLI uses real companies environmental and conservation reports to rate their commitments and promises. The application starts with just six companies at first:
- General Electric
- Hershey
- Nestle
- Select Harvests
- Southern Company (Where I work)
- Verizon

It takes a report from each one of these companies, finds commital sentences that promise things like "reduced CO2 emissions" or "reducing power usage by 15%". And rates each commitment as vague or specific. The more specific commitments that a company promises, the better the score for that company is. Once you run the report you will see that each one of these companies scored less than 60% which is what I am calling my threshold for "mostly specific".
I encourage people to read through these commitments, maybe read through some of the reports, and maybe find a report from a company you like and upload it to see how they did.

## Screenshots

Here is what the web application should look like if ran properly:

![Web application showing the report list, score bar and commitments table](images/web-app.png)

And here is the CLI version:

![Command line output showing each report's score](images/cli.png)

## Files
- src/extract.py: Takes each PDF/report and finds the commitment sentences scattered across the report. This is what shows as a commitment on the site.
- src/scoring.py: Scores each sentence that was extracted as a commitment and describes it as eitehr vague or specific.
- src/pipeline.py: Pipeline.py is sort of the parent file of extract.py and scoring.py. It scores each sentence and then gives the entire report a score based on how many of the sentences were deemed specific.
- src/config.json: This contains the keywords, verbs, and sequences that are used to extract meaningful sentences and then to classify/score them. It also holds the weights and albels of the sequences and they are tunable to optimize the model.
- src/analyze.py: command line version of application, trains the model and analyzes the PDFs and outputs results.
- scripts/run_app.py: serves flask server and API.
- frontend/: Angular app used for UI.
- data/seed/seed.csv: verified test cases to train if ClimateBERT is not used (I used this before implementing ClimateBERT)


## Classifier and Tuning
The Classifier trains on the ClimateBERT climate_specificity dataset with a fallback to the few sentences written into the seed.csv file I mentioned earlier. Each sentence's final score blends two parts:
- Model score (60%): the classifier's chance that the sentence is specific.
- Rule score (40%): a starting value of 0.42 +- the weights of cues found in the sentence.

If a sentence scores a 0.5 or greater it is considered specific, else, vague.

##  Worked Example

Here is how two real sentences from the Verizon 2025 TCFD report move through the pipeline.

### The Commitment:

> "We have set targets to achieve net-zero operational greenhouse gas emissions by 2035 and source renewable energy equivalent to 100% of our annual usage by 2030"

### STEP 1. Is it a commitment? (src/extract.py) 
   Yes because: 
- It is about the environment ("net-zero", "greenhouse gas", "emissions").
- The company is the speaker ("We", "our").
- It contains pledge wording ("by 2035", "by 2030").
- It matches none of the exclusion (hedged) patterns, such as scenario text or "may/could" risk language.

### STEP 2. Which cues does it contain? (src/scoring.py)

| Cue found | Text matched | Weight |
| --- | --- | ---: |
| percentage | 100% | +0.28 |
| target year | by 2035, by 2030 | +0.26 each, 2 counted |
| any year | 2035, 2030 | +0.06 each, 2 counted |

### STEP 3. Rule score. 
  
Start at 0.42, then add 0.28 + (2 x 0.26) + (2 x 0.06) = 0.92. That is 1.34, which is capped at **1.0**.

### STEP 4. Model score. 

The classifier thinks this sentence is specific with probability 0.737.

### STEP 5. Final score. 

(0.6 x 0.737) + (0.4 x 1.0) = **0.842**. That is above 0.5, so the commitment is classified as  specific


## Limitations and What I May Change In the Future
Right now there are a lot of flaws that I would love to work out if I had more time. For example, if one company makes 60 commitment and 20 of them are specific, they would score the same as a company that only made 3 commitments and 1 of them was specific. This seems unjust, because one company is still making more specific commitments which should be weighed more favorably. So perhaps a weighted average or something of the sort could be used.

Additionally, this analysis does not even make an attempt to verify these commitments. If I had more times, I would love to load a reports from the same company over several years and see how often it lives up to  both the vague and specific commitments in the previous years reports. 

## AI Disclosure
As much as I would have loved to complete all of this myself without the help of an AI coding assistant, because of time contraints and wanting to create a semi-sophisticated version of this application, I used Claude to help me create and style the fronend of the application, serve the flask application, and add more keywords, phrases, and sequences to my existing config.json file, and edit the .gitignore.