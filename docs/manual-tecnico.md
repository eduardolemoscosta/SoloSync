# Manual técnico — SoloSync

IFRN — Campus São Paulo do Potengi | Carlos Eduardo Costa de Lemos e Luiz Felipe da Silva

## Visão geral
Aplicação web Django para gestão de propriedades rurais, talhões, plantios, manejos, irrigação e ocorrências. A aplicação core concentra modelos, formulários, rotas e regras de negócio; config contém configurações e rotas gerais. A interface usa templates Django e arquivos estáticos JavaScript/CSS; o mapa utiliza Leaflet. O banco padrão é SQLite.

## Instalação local em ambiente limpo
Pré-requisitos: Git, Python compatível com Django 6.1 (preferencialmente a versão 3.13 usada no projeto), pip e navegador. Execute no terminal:
```bash
git clone https://github.com/eduardolemoscosta/SoloSync.git
cd SoloSync
python -m venv venv
```
Ative o ambiente: Linux/macOS: `source venv/bin/activate`; Windows PowerShell: `.\venv\Scripts\Activate.ps1`.
```bash
python -m pip install -r requirements.txt
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Crie um arquivo .env na raiz (ao lado de manage.py), usando a chave gerada:
```dotenv
DJANGO_DEBUG=True
SECRET_KEY=SUBSTITUA_PELA_CHAVE_GERADA
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost,http://127.0.0.1
SQLITE_PATH=db.sqlite3
MEDIA_ROOT=media
```
Não copie diretamente os caminhos de produção de .env.example para a instalação local.
```bash
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver
```
Acesse http://127.0.0.1:8000/. Opcional: execute `python manage.py createsuperuser` para acesso a /admin/.

## Organização
- config/settings.py: banco, segurança, autenticação e arquivos estáticos.
- config/urls.py e core/urls.py: rotas.
- core/forms.py: validação e formulários; core/models.py: persistência; core/views.py: processamento das solicitações.
- templates/: páginas; static/: recursos estáticos; requirements.txt: dependências (Django, Pillow, Shapely, python-dotenv, Gunicorn e outras).
- manage.py: comandos de administração.

## Manutenção e diagnóstico
Execute `python manage.py check` após alterações. Em mudanças de modelos, revise e aplique migrações. Em produção, use HTTPS, DEBUG=False, chave secreta exclusiva e origens CSRF corretas; nunca publique .env nem dados de usuários. Faça cópias consistentes do SQLite e dos arquivos de mídia. Consulte [DEPLOYMENT.md](../DEPLOYMENT.md) para implantação. Em caso de erro no login/cadastro, verifique os logs e a configuração de HTTPS e cookies; não desative proteções em produção para contornar falhas.

## Evidência de instalação limpa
Roteiro preparado, execução independente ainda não comprovada. Registrar data, sistema operacional, versão Python, resultado dos comandos, responsável e captura da aplicação aberta.
