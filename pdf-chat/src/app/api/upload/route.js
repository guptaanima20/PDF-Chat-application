// src/app/api/upload/route.js
export async function POST(request) {
  const formData = await request.formData();
  const file = formData.get("file");

  // Python backend ko bhejo
  const backendFormData = new FormData();
  backendFormData.append("file", file);

  const response = await fetch("http://localhost:8000/upload", {
    method: "POST",
    body: backendFormData,
  });

  const data = await response.json();
  return Response.json(data);
}
