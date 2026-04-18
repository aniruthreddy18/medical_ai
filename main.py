import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination

app = FastAPI(title="Medical AI Diagnosis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Step 1: Define structure
model = DiscreteBayesianNetwork([
    ('Disease', 'Fever'),
    ('Disease', 'Headache'),
    ('Disease', 'Chills')
])

# Step 2: Probabilities
cpd_disease = TabularCPD(variable='Disease', variable_card=2, values=[[0.6], [0.4]])
cpd_fever = TabularCPD(variable='Fever', variable_card=2, values=[[0.2, 0.1], [0.8, 0.9]], evidence=['Disease'], evidence_card=[2])
cpd_headache = TabularCPD(variable='Headache', variable_card=2, values=[[0.4, 0.3], [0.6, 0.7]], evidence=['Disease'], evidence_card=[2])
cpd_chills = TabularCPD(variable='Chills', variable_card=2, values=[[0.8, 0.1], [0.2, 0.9]], evidence=['Disease'], evidence_card=[2])
model.add_cpds(cpd_disease, cpd_fever, cpd_headache, cpd_chills)
model.check_model()
inference = VariableElimination(model)

class Symptoms(BaseModel):
    fever: bool
    headache: bool
    chills: bool

# Mount static folder
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
def read_index():
    return FileResponse("frontend/index.html")

@app.post("/predict")
def predict(symptoms: Symptoms):
    evidence = {
        'Fever': int(symptoms.fever),
        'Headache': int(symptoms.headache),
        'Chills': int(symptoms.chills)
    }
    result = inference.query(variables=['Disease'], evidence=evidence)
    flu_prob = result.values[0] * 100
    malaria_prob = result.values[1] * 100
    
    return {
        "flu_probability": round(flu_prob, 2),
        "malaria_probability": round(malaria_prob, 2),
        "highest_risk": "Flu" if flu_prob > malaria_prob else "Malaria"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
