// src/app/api/chat/route.js
export async function POST(request) {
  const { question, history } = await request.json();

  const response = await fetch("http://localhost:8000/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });

  const data = await response.json();
  return Response.json(data);
}
