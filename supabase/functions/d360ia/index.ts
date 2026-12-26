// Assistente de IA do 360°: desativado por decisão do Luiz (26/12/2026). O que o discípulo escreve fica só no aplicativo.
// Esta função não lê dados nem chama serviço externo.
Deno.serve(() => new Response(JSON.stringify({ erro: 'desligada' }), { status: 410, headers: { 'Content-Type': 'application/json' } }));
