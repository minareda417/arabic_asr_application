import gradio as gr
import fastapi
from fastapi import FastAPI, UploadFile, File
import uvicorn
from transformers import AutoModelForSpeechSeq2Seq, WhisperTokenizer, WhisperFeatureExtractor, pipeline
from peft import PeftModel
import shutil
import os

app = FastAPI()

base_model_name = "openai/whisper-small"
adapter_path = "./checkpoint-6000"

model = AutoModelForSpeechSeq2Seq.from_pretrained(base_model_name)
model = PeftModel.from_pretrained(model, adapter_path)

tokenizer = WhisperTokenizer.from_pretrained(base_model_name)
feature_extractor = WhisperFeatureExtractor.from_pretrained(base_model_name)


transcriber = pipeline("automatic-speech-recognition", model = model, tokenizer=tokenizer, feature_extractor=feature_extractor)

@app.get('/')
def read_root():
    return {'message': 'ASR API is live! Go to /gradio to use it'}

@app.post('/api/transcribe')
async def transcribe_audio(audio_file: UploadFile = File(...)):
    temp_file_path = f'temp_{audio_file}'
    try:
        with open(temp_file_path, 'wb') as buffer:
            shutil.copyfileobj(audio_file.file, buffer)
        result = transcriber(temp_file_path)
        return {'Transcribtion': result['text']}
    except Exception as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return {'error': e}
    
def gradio_transcribe(audio_file: str):
    if audio_file is None:
        return "No audio provided"
    result = transcriber(audio_file)
    return result['text']

io = gr.Interface(
    fn=gradio_transcribe,
    inputs=gr.Audio(sources=["microphone", "upload"], type="filepath"),
    outputs="text",
    title="Fine-Tuned ASR Model",
    description="Record your voice or upload an audio file to test the local checkpoint."
)

app = gr.mount_gradio_app(app, io, path="/gradio")
        

if __name__ == "__main__":
    uvicorn.run(app, host='0.0.0.0', port = 7860)