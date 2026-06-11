import os
from typing import List, Optional, TypedDict
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from google import genai as google_genai
from langgraph.graph import StateGraph, END

import datetime
import httpx

load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

vectorstore = None
retriever = None
chat_history = []

class ChatRequest(BaseModel):
    question: str
    history: Optional[List] = []

class ChatResponse(BaseModel):
    answer: str

# State define karo
class AgentState(TypedDict):
    question: str
    answer: str
    use_rag: bool

# Google client
google_client = google_genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

# LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    temperature=0.2,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

# GeminiEmbeddings
class GeminiEmbeddings:
    def embed_documents(self, texts):
        embeddings = []
        for text in texts:
            clean_text = text.encode('utf-8', errors='ignore').decode('utf-8')
            result = google_client.models.embed_content(
                model="gemini-embedding-001",
                contents=clean_text
            )
            embeddings.append(result.embeddings[0].values)
        return embeddings

    def embed_query(self, text):
        clean_text = text.encode('utf-8', errors='ignore').decode('utf-8')
        result = google_client.models.embed_content(
            model="gemini-embedding-001",
            contents=clean_text
        )
        return result.embeddings[0].values

embeddings = GeminiEmbeddings()

    
def router_node(state: AgentState):
    print(f"Vectorstore is: {vectorstore}")  # Debug
    
    if vectorstore is None:
        print("Router: GENERAL (no vectorstore)")
        return {**state, "use_rag": False}
    
    # General keywords
    general_keywords = [
        "weather", "temperature",
        "today", "tomorrow",
        "cricket", "movie", "news"
    ]
    
    question = state["question"].lower()
    is_general = any(
        word in question
        for word in general_keywords
    )
    
    if is_general:
        print("Router: GENERAL (keyword)")
        return {**state, "use_rag": False}
    
    print("Router: RAG")
    return {**state, "use_rag": True}


# Node 2 — RAG Agent
def rag_node(state: AgentState):
    docs = retriever.invoke(state["question"])
    context = "\n\n".join(
        doc.page_content for doc in docs
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Answer based on context.
        If answer not in context — 
        reply exactly: FALLBACK_TO_GENERAL
        
        Context: {context}"""),
        ("human", "{question}")
    ])
    
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({
        "context": context,
        "question": state["question"]
    })
    
    # Fallback check
    if "FALLBACK_TO_GENERAL" in answer:
        print("RAG: Falling back to general!")
        response = llm.invoke([
            HumanMessage(content=state["question"])
        ])
        answer = response.content
    
    return {**state, "answer": answer}

# Node 3 — General Agent
def general_node(state: AgentState):
    question = state["question"].lower()
    today = datetime.datetime.now().strftime(
        "%B %d, %Y"
    )
    
    # Weather question
    if any(word in question for word in
           ["weather", "temperature", "forecast"]):
        city = "Meerut"
        cities = ["delhi", "mumbai", "bangalore",
                  "meerut", "pune", "hyderabad"]
        for c in cities:
            if c in question:
                city = c
                break
        try:
            resp = httpx.get(
                f"https://wttr.in/{city}?format=3",
                timeout=5
            )
            weather = resp.text
            prompt = (
                f"Today is {today}. "
                f"Current weather: {weather}. "
                f"Question: {state['question']}"
            )
        except:
            prompt = (
                f"Today is {today}. "
                f"{state['question']}"
            )
    else:
        prompt = (
            f"Today is {today}. "
            f"{state['question']}"
        )
    
 
    response = llm.invoke([
        HumanMessage(content=prompt)
    ])
    
    answer = response.content
    if isinstance(answer, list):
        answer = " ".join([
            item.get("text", "")
            if isinstance(item, dict)
            else str(item)
            for item in answer
        ])
    
    return {**state, "answer": answer}

# Router function
def should_use_rag(state: AgentState):
    if state["use_rag"]:
        return "rag"
    return "general"

# Graph banao
def create_graph():
    graph = StateGraph(AgentState)
    graph.add_node("router", router_node)
    graph.add_node("rag", rag_node)
    graph.add_node("general", general_node)
    
    graph.set_entry_point("router")
    
    graph.add_conditional_edges(
        "router",
        should_use_rag,
        {
            "rag": "rag",
            "general": "general"
        }
    )
    
    graph.add_edge("rag", END)
    graph.add_edge("general", END)
    
    return graph.compile()

agent = create_graph()


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    global vectorstore, retriever, chat_history
    

    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    loader = PyPDFLoader(file_path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(docs)

    for chunk in chunks:
        chunk.page_content = chunk.page_content.encode('utf-8', errors='ignore').decode('utf-8')

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="pdf_docs"
    )

    retriever = vectorstore.as_retriever(
        search_kwargs={"k": 3}
    )

    chat_history = []
    return {
        "message": "PDF processed!",
        "chunks": len(chunks)
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    global retriever, chat_history

    if not retriever:
        return ChatResponse(
            answer="Please upload a PDF first!"
        )
    
    # LangGraph Agent ko invoke kiya
    result = agent.invoke({
        "question": request.question,
        "answer": "",
        "use_rag": False
    })

    answer = result["answer"]

    # Agar answer list ke roop me aaye toh string me convert karein
    if isinstance(answer, list):
        answer = " ".join([
            item.get("text", "") 
            if isinstance(item, dict) 
            else str(item) 
            for item in answer
        ])

    # [FIX] Return se PEHLE history update kari taaki code execute ho
    chat_history.append(HumanMessage(content=request.question))
    chat_history.append(AIMessage(content=answer))

    # Sabse aakhiri me response return hoga
    return ChatResponse(answer=answer)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "vectorstore": vectorstore is not None
    }