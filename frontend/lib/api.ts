import { MatchedRule, Visual } from "@/types";

export type StreamChunk =
  | { type: "text"; data: string }
  | { type: "visual"; visual: Visual }
  | { type: "metadata"; matchedRules?: MatchedRule[]; additionalRules?: MatchedRule[]; suggestedQuestions?: string[] }
  | { type: "error"; error: string };

export async function* streamChat(
  message: string,
  sessionId?: string,
  isMobile?: boolean
): AsyncGenerator<StreamChunk, void, unknown> {
  // Same-origin route; it adds the backend key on the server.
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      is_mobile: isMobile,
    }),
  });

  if (!response.ok) {
    if (response.status === 429) {
      throw new Error("Too many requests. Please wait a minute and try again.");
    }
    throw new Error(`HTTP error! status: ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error("No response body");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  const processSSEMessage = (sseMessage: string): StreamChunk | null => {
    const lines = sseMessage.split("\n");
    let eventType = "message";
    let data = "";

    for (const line of lines) {
      if (line.startsWith("event: ")) {
        eventType = line.slice(7).trim();
      } else if (line.startsWith("data: ")) {
        data = line.slice(6);
      }
    }

    if (!data) return null;

    try {
      const parsed = JSON.parse(data);

      // Handle visual events
      if (eventType === "visual") {
        return {
          type: "visual",
          visual: parsed as Visual,
        };
      }

      // Handle metadata events
      if (eventType === "metadata") {
        return {
          type: "metadata",
          matchedRules: parsed.matched_rules,
          additionalRules: parsed.additional_rules,
          suggestedQuestions: parsed.suggested_questions,
        };
      }

      // Handle text chunks (new format with type field)
      if (parsed.type === "text" && parsed.text !== undefined) {
        return { type: "text", data: parsed.text };
      }

      // Handle errors
      if (parsed.type === "error" || parsed.error) {
        return { type: "error", error: parsed.error || "Unknown error" };
      }

      // Legacy format support (text field without type)
      if (parsed.text !== undefined) {
        return { type: "text", data: parsed.text };
      }
    } catch (e) {
      // If JSON parsing fails, treat as raw text for backwards compatibility
      if (e instanceof SyntaxError) {
        return { type: "text", data };
      }
      throw e;
    }

    return null;
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // Process complete SSE messages (each ends with \n\n)
    const messages = buffer.split("\n\n");
    // Keep the last potentially incomplete message in the buffer
    buffer = messages.pop() || "";

    for (const msg of messages) {
      const chunk = processSSEMessage(msg);
      if (chunk) {
        yield chunk;
      }
    }
  }

  // Process any remaining data in the buffer
  if (buffer) {
    const chunk = processSSEMessage(buffer);
    if (chunk) {
      yield chunk;
    }
  }
}
