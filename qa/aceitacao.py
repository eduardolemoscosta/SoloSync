"""Testes de aceitação em navegador, com dados fictícios e banco descartável."""
import json, os, traceback
from pathlib import Path
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.contrib.auth.models import User
from core.models import Propriedade, Talhao, Plantio
from playwright.sync_api import sync_playwright, expect

out=Path("evidencias")
out.mkdir(exist_ok=True)
user=User.objects.create_user(username="qa_soloteste",password="Teste!SoloSync-8472")
base="http://127.0.0.1:8000"
results=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":1000}, locale="pt-BR")
    page.set_default_timeout(15000)
    page.goto(base+"/accounts/login/")
    page.screenshot(path=str(out/"login.png"),full_page=True)
    page.locator("#id_username").fill(user.username)
    page.locator("#id_password").fill("Teste!SoloSync-8472")
    page.locator("form button[type=submit]").click()
    page.wait_for_url(base+"/")
    page.screenshot(path=str(out/"dashboard.png"),full_page=True)
    def run(code, fn):
        try:
            fn()
            results.append({"teste":code,"resultado":"PASSOU"})
        except Exception:
            results.append({"teste":code,"resultado":"FALHOU","detalhe":traceback.format_exc()})
        finally:
            page.screenshot(path=str(out/(code+".png")),full_page=True)
    def ta1():
        page.goto(base+"/propriedades/nova/")
        page.locator("#id_nome").fill("Fazenda Teste")
        page.locator("#id_cidade").fill("São Paulo do Potengi")
        page.locator("#id_estado").fill("RN")
        page.locator(".leaflet-pm-icon-polygon").click(timeout=25000)
        m=page.locator("#mapPropriedadePicker")
        for x,y in [(180,140),(280,140),(280,220),(180,220),(180,140)]:
            m.click(position={"x":x,"y":y})
        expect(page.locator("#id_contorno_geojson")).not_to_have_value("")
        page.screenshot(path=str(out/"nova-propriedade.png"),full_page=True)
        page.locator("form button[type=submit]").click()
        page.wait_for_url("**/propriedades/")
        expect(page.locator("#lista-propriedades")).to_contain_text("Fazenda Teste")
        assert Propriedade.objects.filter(usuario=user,nome="Fazenda Teste",contorno_geojson__isnull=False).exists()
    run("TA-01",ta1)
    prop=Propriedade.objects.filter(usuario=user,nome="Fazenda Teste").first()
    if not prop:
        prop=Propriedade.objects.create(usuario=user,nome="Propriedade de teste independente",latitude_sede=-5.89,longitude_sede=-35.76)
    talhao=Talhao.objects.create(propriedade=prop,nome="Talhao teste",area_m2=1000)
    def fill(cultura):
        page.goto(base+"/plantios/novo/")
        page.locator("#id_talhao").select_option(str(talhao.pk))
        page.locator("#id_status").select_option("ATIVO")
        page.locator("#id_cultura").fill(cultura)
        page.locator("#id_data_plantio").fill("2026-12-14")
    def ta2():
        fill("Milho")
        page.locator("#id_ciclo_dias_estimado").fill("90")
        page.locator("form button[type=submit]").click()
        page.wait_for_url("**/plantios/")
        expect(page.locator("#lista-plantios")).to_contain_text("Milho")
        assert Plantio.objects.filter(talhao=talhao,cultura="Milho",ciclo_dias_estimado=90).exists()
    run("TA-02",ta2)
    def ta3():
        fill("Plantio invalido teste")
        page.locator("#id_ciclo_dias_estimado").fill("")
        page.locator("form button[type=submit]").click()
        # Verifica que a validação impediu a persistência e manteve o usuário no formulário.
        expect(page.locator(".text-danger, .invalid-feedback, :invalid").first).to_be_visible()
        assert page.url.endswith("/plantios/novo/")
        assert not Plantio.objects.filter(talhao=talhao,cultura="Plantio invalido teste").exists()
    run("TA-03",ta3)
    browser.close()
(out/"resultados.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
print(json.dumps(results,ensure_ascii=False,indent=2))
assert all(r["resultado"]=="PASSOU" for r in results)
