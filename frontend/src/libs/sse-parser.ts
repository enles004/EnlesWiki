export async function* parseSSEStream(
      response: Response
): AsyncGenerator<{ type: string; data: Record<string, unknown> }> {
      const reader = response.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split("\n");
            buffer = lines.pop() || "";

            let currentType = "";
            for (const line of lines) {
                  if (line.startsWith("event: ")) {
                        currentType = line.slice(7).trim();
                  } else if (line.startsWith("data: ") && currentType) {
                        yield { type: currentType, data: JSON.parse(line.slice(6)) };
                        currentType = "";
                  }
            }
      }
}
