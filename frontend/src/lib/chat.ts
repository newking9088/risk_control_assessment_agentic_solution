interface Question {
  session_id: string;
  message: string;
  assessment_id: string | null;
}

/** Ask the model, and pass on each piece of the answer as it arrives. */
export async function ask(question: Question, onToken: (token: string) => void): Promise<void> {
  const res = await fetch("/api/v1/chat", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(question),
  });
  if (!res.ok || !res.body) throw new Error(`The chat answered ${res.status}`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let rest = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    // A piece from the network can end in the middle of a line. Keep that part for later.
    const lines = (rest + decoder.decode(value, { stream: true })).split("\n");
    rest = lines.pop() ?? "";
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const event = JSON.parse(line.slice(6));
      if (event.type === "chat:token") onToken(event.token);
      if (event.type === "chat:error") throw new Error(event.message);
    }
  }
}
