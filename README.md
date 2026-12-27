# Surviman AI Studio — MVP

Aplicação web inicial para gerar vídeos verticais narrados a partir de um tema.

## O que esta versão faz
- Página responsiva para celular com botão **GERAR VÍDEO**
- Cria roteiro e cenas usando OpenAI API (opcional; configure `OPENAI_API_KEY`)
- Narração em português com `edge-tts` (usa serviço online da Microsoft; pode mudar/disponibilidade)
- Cria legendas SRT simples
- Renderiza MP4 vertical 1080x1920 com cartões visuais animados por transição/zoom, narração e legendas via FFmpeg

**Limitação honesta:** este MVP ainda não gera cenas cinematográficas por IA nem personagens 3D como o kit Surviman original. Gera um vídeo narrativo com cenas gráficas, texto, movimento suave e áudio. Para imagens IA por cena, será necessário integrar um provedor de geração de imagens/vídeos e configurar sua API.

## Requisitos
- Python 3.11+
- FFmpeg instalado no sistema
- Chave OpenAI (opcional, para roteiro mais criativo)
- Internet para edge-tts

## Rodar localmente
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# configure OPENAI_API_KEY se quiser
uvicorn app:app --host 0.0.0.0 --port 8000
```
Abra `http://localhost:8000`.

## Hospedagem
Pode ser hospedado em um serviço que aceite Python e FFmpeg. Em serviços com disco temporário, os vídeos podem ser apagados após reinício. Configure armazenamento persistente se for publicar para uso real.

## Segurança
Não coloque sua chave de API no HTML ou no navegador. Configure-a apenas como variável de ambiente no servidor. Adicione autenticação, limites de uso e armazenamento persistente antes de abrir publicamente.
