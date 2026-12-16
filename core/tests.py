import json
from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from .models import (
    Propriedade, Talhao, Plantio, Manejo, Irrigacao, Ocorrencia, PerfilUsuario, RegistroIrrigacao,
)
from datetime import date


class PropriedadeHierarchyTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='fazendeiro_joao', password='password123')
        self.propriedade1 = Propriedade.objects.create(
            usuario=self.user,
            nome='Fazenda Santa Luzia',
            cidade='Petrolina',
            estado='PE',
            latitude_sede=-9.3891,
            longitude_sede=-40.5027,
            area_total_ha=150.00
        )
        self.propriedade2 = Propriedade.objects.create(
            usuario=self.user,
            nome='Sítio Boa Vista',
            cidade='Juazeiro',
            estado='BA',
            latitude_sede=-9.4167,
            longitude_sede=-40.5000,
            area_total_ha=45.50
        )
        self.talhao1 = Talhao.objects.create(
            propriedade=self.propriedade1,
            nome='Talhão 01 - Manga',
            area_m2=20000.0,
            tipo_solo='Arenoso',
            coordenadas_json={
                "type": "Polygon",
                "coordinates": [[[-40.50, -9.38], [-40.50, -9.39], [-40.51, -9.39], [-40.51, -9.38], [-40.50, -9.38]]]
            }
        )
        self.talhao2 = Talhao.objects.create(
            propriedade=self.propriedade1,
            nome='Talhão 02 - Uva',
            area_m2=30000.0,
            tipo_solo='Argiloso',
            coordenadas_json={
                "type": "Polygon",
                "coordinates": [[[-40.51, -9.38], [-40.51, -9.39], [-40.52, -9.39], [-40.52, -9.38], [-40.51, -9.38]]]
            }
        )

    def test_propriedade_str_and_relation(self):
        self.assertEqual(str(self.propriedade1), 'Fazenda Santa Luzia (fazendeiro_joao)')
        self.assertEqual(self.propriedade1.talhoes.count(), 2)
        self.assertEqual(self.propriedade2.talhoes.count(), 0)

    def test_talhao_str_and_properties(self):
        self.assertEqual(str(self.talhao1), 'Talhão 01 - Manga - Fazenda Santa Luzia')
        self.assertEqual(self.talhao1.usuario, self.user)
        self.assertIsNotNone(self.talhao1.coordenadas)

    def test_busca_ajax_propriedades(self):
        url = reverse('propriedade_buscar')
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('propriedade_list')), f'data-search-url="{url}"')
        for termo, ids in [
            (' Santa LUZIA ', [self.propriedade1.pk]),
            ('juazeiro', [self.propriedade2.pk]),
            ('ba', [self.propriedade2.pk]),
            ('inexistente', []),
            ('', [self.propriedade1.pk, self.propriedade2.pk]),
        ]:
            with self.subTest(termo=termo):
                resposta = self.client.get(url, {'q': termo})
                self.assertCountEqual(resposta.json()['ids'], ids)
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_propriedade_crud_views(self):
        self.client.login(username='fazendeiro_joao', password='password123')
        res = self.client.get(reverse('propriedade_list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Fazenda Santa Luzia')
        self.assertContains(res, 'Sítio Boa Vista')

        res = self.client.post(reverse('propriedade_create'), {
            'nome': 'Chácara Recanto Verde',
            'cidade': 'Casa Nova',
            'estado': 'BA',
            'latitude_sede': -9.16,
            'longitude_sede': -40.97,
            'area_total_ha': 12.0
        })
        self.assertEqual(res.status_code, 302)
        self.assertTrue(Propriedade.objects.filter(nome='Chácara Recanto Verde', usuario=self.user).exists())

        chacara = Propriedade.objects.get(nome='Chácara Recanto Verde')
        res = self.client.post(reverse('propriedade_update', kwargs={'pk': chacara.pk}), {
            'nome': 'Chácara Recanto Verde Atualizada',
            'cidade': 'Casa Nova',
            'estado': 'BA',
            'latitude_sede': -9.16,
            'longitude_sede': -40.97,
            'area_total_ha': 15.0
        })
        self.assertEqual(res.status_code, 302)
        chacara.refresh_from_db()
        self.assertEqual(chacara.nome, 'Chácara Recanto Verde Atualizada')
        self.assertEqual(chacara.area_total_ha, 15.0)

        res = self.client.post(reverse('propriedade_delete', kwargs={'pk': chacara.pk}))
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Propriedade.objects.filter(pk=chacara.pk).exists())

    def test_talhao_create_in_propriedade(self):
        self.client.login(username='fazendeiro_joao', password='password123')
        res = self.client.post(reverse('talhao_create'), {
            'propriedade': self.propriedade2.id,
            'nome': 'Talhão B1',
            'area_m2': 15000.0,
            'tipo_solo': 'Misto',
            'coordenadas_json': '{"type": "Polygon", "coordinates": []}'
        })
        self.assertEqual(res.status_code, 302)
        self.assertTrue(Talhao.objects.filter(nome='Talhão B1', propriedade=self.propriedade2).exists())

    def test_unir_talhoes_mesma_propriedade(self):
        self.client.login(username='fazendeiro_joao', password='password123')
        res = self.client.post(reverse('talhoes_unir'), {
            'talhoes_ids': [self.talhao1.id, self.talhao2.id],
            'novo_nome': 'Talhão Unificado 01+02',
            'tipo_solo': 'Misto'
        })
        self.assertEqual(res.status_code, 302)
        unificado = Talhao.objects.filter(nome='Talhão Unificado 01+02').first()
        self.assertIsNotNone(unificado)
        self.assertEqual(unificado.propriedade, self.propriedade1)
        self.assertEqual(unificado.area_m2, 50000.0)


    def test_uniao_transfere_plantios_ativos_e_seus_registros(self):
        milho = Plantio.objects.create(talhao=self.talhao1, cultura='Milho', status='ATIVO')
        feijao = Plantio.objects.create(talhao=self.talhao2, cultura='Feijão', status='ATIVO')
        manejo = Manejo.objects.create(
            plantio=milho, tipo_operacao='Adubação de Cobertura',
            produto_insumo='Composto', dosagem_quantidade='10 kg',
        )
        irrigacao = Irrigacao.objects.create(plantio=feijao, duracao_minutos=30)
        self.client.force_login(self.user)

        resposta = self.client.post(reverse('talhoes_unir'), {
            'talhoes_ids': [self.talhao1.pk, self.talhao2.pk],
            'novo_nome': 'Talhão unificado com plantios',
            'tipo_solo': 'Misto',
        })

        self.assertRedirects(resposta, reverse('talhao_list'))
        unificado = self.propriedade1.talhoes.get(nome='Talhão unificado com plantios')
        self.assertEqual(unificado.area_m2, 50000.0)
        self.assertCountEqual(
            unificado.plantios.filter(status='ATIVO').values_list('pk', flat=True),
            [milho.pk, feijao.pk],
        )
        self.assertTrue(milho.manejos.filter(pk=manejo.pk).exists())
        self.assertTrue(feijao.irrigacoes.filter(pk=irrigacao.pk).exists())
        self.assertFalse(Talhao.objects.filter(pk__in=[self.talhao1.pk, self.talhao2.pk]).exists())


class TalhaoDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='produtor1', password='password123')
        self.propriedade = Propriedade.objects.create(
            usuario=self.user,
            nome='Fazenda Modelo',
            latitude_sede=-5.8958,
            longitude_sede=-35.7633,
            area_total_ha=50.0
        )
        self.talhao = Talhao.objects.create(
            propriedade=self.propriedade,
            nome='Talhão Sul - Milho',
            area_m2=25000.0,
            tipo_solo='Argiloso',
            coordenadas_json={
                "type": "Polygon",
                "coordinates": [[[-35.60, -6.15], [-35.60, -6.16], [-35.61, -6.16], [-35.61, -6.15], [-35.60, -6.15]]]
            },
            observacoes='Solo fértil com declive suave.'
        )
        self.plantio = Plantio.objects.create(
            talhao=self.talhao,
            cultura='Milho Híbrido',
            variedade='DKB 390',
            data_plantio=date.today(),
            ciclo_dias_estimado=120,
            status='ATIVO'
        )
        self.manejo = Manejo.objects.create(
            plantio=self.plantio,
            data=date.today(),
            tipo_operacao='Adubação de Cobertura',
            produto_insumo='Ureia 45%',
            dosagem_quantidade='150 kg/ha',
            observacoes='Aplicação realizada antes da chuva.'
        )
        self.irrigacao = Irrigacao.objects.create(
            plantio=self.plantio,
            duracao_minutos=90,
            lamina_ou_volume='15 mm',
            observacoes='Gotejamento setor 1'
        )
        self.ocorrencia = Ocorrencia.objects.create(
            plantio=self.plantio,
            data=date.today(),
            tipo='Praga',
            descricao='Lagarta-do-cartucho detectada em 5% das plantas',
            acao_tomada='Pulverização biológica com Bacillus thuringiensis agendada'
        )

    def test_dashboard_requires_login(self):
        url = reverse('talhao_dashboard', kwargs={'pk': self.talhao.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)

    def test_dashboard_view_authenticated(self):
        self.client.login(username='produtor1', password='password123')
        url = reverse('talhao_dashboard', kwargs={'pk': self.talhao.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/talhao_dashboard.html')
        self.assertEqual(response.context['talhao'], self.talhao)
        self.assertEqual(response.context['plantio_ativo'], self.plantio)
        self.assertEqual(response.context['area_ha'], 2.5)
        self.assertEqual(response.context['total_adubacoes'], 1)
        self.assertEqual(response.context['total_irrigacoes'], 1)
        self.assertEqual(response.context['total_ocorrencias'], 1)
        self.assertEqual(response.context['total_aplicacoes'], 2)
        self.assertContains(response, 'Talhão Sul - Milho')
        self.assertContains(response, 'Milho Híbrido')
        self.assertContains(response, 'Lagarta-do-cartucho')
        self.assertContains(response, 'Fazenda Modelo')

    def test_signup_redirects_to_propriedade_create(self):
        response = self.client.post(reverse('signup'), {
            'username': 'usuario_onboarding',
            'password1': 'Teste123SenhaForte!#',
            'password2': 'Teste123SenhaForte!#',
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('propriedade_create'))
        novo_user = User.objects.filter(username='usuario_onboarding').first()
        self.assertIsNotNone(novo_user)


class CrossUserAccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='SenhaForte123!')
        self.other = User.objects.create_user(username='other', password='SenhaForte123!')
        self.property = Propriedade.objects.create(
            usuario=self.owner,
            nome='Fazenda Restrita',
            latitude_sede=-5.89,
            longitude_sede=-35.76,
            area_total_ha=10,
        )
        self.talhao = Talhao.objects.create(
            propriedade=self.property,
            nome='Talhão Restrito',
            area_m2=1000,
            tipo_solo='Misto',
        )
        self.plantio = Plantio.objects.create(
            talhao=self.talhao,
            cultura='Milho',
            data_plantio=date.today(),
            ciclo_dias_estimado=120,
            status='ATIVO',
        )
        self.client.login(username='other', password='SenhaForte123!')

    def test_user_cannot_view_or_edit_other_property(self):
        self.assertEqual(self.client.get(reverse('propriedade_update', args=[self.property.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('propriedade_delete', args=[self.property.pk])).status_code, 404)

    def test_user_cannot_view_or_edit_other_talhao(self):
        self.assertEqual(self.client.get(reverse('talhao_dashboard', args=[self.talhao.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('talhao_update', args=[self.talhao.pk])).status_code, 404)

    def test_user_cannot_view_or_edit_other_plantio(self):
        self.assertEqual(self.client.get(reverse('plantio_detail', args=[self.plantio.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('plantio_update', args=[self.plantio.pk])).status_code, 404)

    def test_list_views_do_not_disclose_other_records(self):
        response = self.client.get(reverse('propriedade_buscar'), {'q': 'Restrita'})
        self.assertEqual(response.json(), {'ids': []})
        response = self.client.get(reverse('dashboard'))
        self.assertNotContains(response, 'Fazenda Restrita', status_code=200)
        response = self.client.get(reverse('propriedade_list'))
        self.assertNotContains(response, 'Fazenda Restrita', status_code=200)


class StaticAssetTests(TestCase):
    def test_javascript_asset_is_available(self):
        from django.test import override_settings
        from django.contrib.staticfiles.storage import staticfiles_storage
        from django.contrib.staticfiles import finders

        self.assertTrue(finders.find('js/solosync.js'))



class DivisaoTalhaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='produtor_divisao')
        cls.propriedade = Propriedade.objects.create(
            usuario=cls.user, nome='Fazenda', latitude_sede=-5, longitude_sede=-35
        )
        cls.talhao = Talhao.objects.create(
            propriedade=cls.propriedade, nome='Original', area_m2=100,
            tipo_solo='Misto', sistema_irrigacao='GOTEJAMENTO', observacoes='Observação original',
        )
        cls.plantio = Plantio.objects.create(
            talhao=cls.talhao, cultura='Milho', variedade='Doce',
            data_plantio=date(2026, 10, 15), ciclo_dias_estimado=100, status='ATIVO',
        )
        cls.manejo = Manejo.objects.create(
            plantio=cls.plantio, tipo_operacao='Adubação de Cobertura',
            produto_insumo='Composto', dosagem_quantidade='10 kg',
        )
        cls.poligono = '{"type":"Polygon","coordinates":[[[-35,-5],[-34,-5],[-34,-6],[-35,-5]]]}'

    def setUp(self):
        self.client.force_login(self.user)

    def test_fracionamento_mantem_plantios_em_andamento_em_todas_as_fracoes(self):
        Plantio.objects.create(talhao=self.talhao, cultura='Feijão', status='FINALIZADO')
        Plantio.objects.create(talhao=self.talhao, cultura='Preparo de Solo', status='PREPARO')
        Plantio.objects.create(talhao=self.talhao, cultura='Mandioca', status='COLHEITA')
        response = self.client.post(reverse('talhoes_dividir', args=[self.talhao.pk]), {
            'fracao_nome[]': ['Primeira', 'Segunda', 'Terceira'],
            'fracao_area[]': ['40', '35', '25'],
        })
        self.assertRedirects(response, reverse('talhao_list'), fetch_redirect_response=False)
        self.plantio.refresh_from_db()
        self.assertEqual(self.plantio.talhao.nome, 'Primeira')
        self.assertTrue(self.plantio.manejos.filter(pk=self.manejo.pk).exists())
        self.assertTrue(self.plantio.talhao.plantios.filter(status='FINALIZADO').exists())
        for nome, area in [('Segunda', 35), ('Terceira', 25)]:
            with self.subTest(nome=nome):
                fracao = self.propriedade.talhoes.get(nome=nome)
                self.assertEqual(fracao.area_m2, area)
                self.assertEqual(fracao.sistema_irrigacao, 'GOTEJAMENTO')
                self.assertEqual(fracao.observacoes, 'Observação original')
                self.assertCountEqual(
                    fracao.plantios.values_list('status', flat=True),
                    ['ATIVO', 'PREPARO', 'COLHEITA'],
                )
                plantio = fracao.plantios.get(status='ATIVO')
                self.assertEqual(plantio.cultura, self.plantio.cultura)
                self.assertEqual(plantio.variedade, self.plantio.variedade)
                self.assertEqual(plantio.data_plantio, self.plantio.data_plantio)
                self.assertEqual(plantio.ciclo_dias_estimado, self.plantio.ciclo_dias_estimado)
                self.assertFalse(plantio.manejos.exists())

    def test_corte_no_mapa_valida_todas_as_fracoes_antes_de_salvar(self):
        url = reverse('dividir_talhao_mapa')
        dados = {
            'talhao_id': self.talhao.pk,
            'corte_nomes[]': ['Primeira', 'Segunda'],
            'corte_areas[]': ['40', '60'],
            'corte_geojsons[]': [self.poligono, self.poligono],
        }
        casos = [
            {'corte_geojsons[]': [self.poligono]},
            {'corte_geojsons[]': [self.poligono, '{"type":"Polygon","coordinates":[]}']},
            {'corte_areas[]': ['40']},
            {'corte_areas[]': ['40', '50']},
            {'corte_areas[]': ['NaN', '60']},
            {'corte_areas[]': ['-40', '140']},
        ]
        for alteracao in casos:
            with self.subTest(dados=alteracao):
                self.client.post(url, {**dados, **alteracao})
                self.talhao.refresh_from_db()
                self.assertEqual(self.talhao.nome, 'Original')
                self.assertEqual(self.talhao.area_m2, 100)
                self.assertEqual(self.propriedade.talhoes.count(), 1)

        self.client.post(url, dados)
        self.plantio.refresh_from_db()
        self.assertEqual(self.plantio.talhao.nome, 'Primeira')
        self.assertEqual(self.plantio.talhao.coordenadas_json['type'], 'Polygon')
        segunda = self.propriedade.talhoes.get(nome='Segunda')
        self.assertEqual(segunda.area_m2, 60)
        self.assertEqual(segunda.plantios.get(status='ATIVO').cultura, self.plantio.cultura)


class RegistroTalhaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='produtor_registros')
        cls.geojson = {
            'type': 'Feature',
            'geometry': {'type': 'Polygon', 'coordinates': [[[-35, -5], [-34, -5], [-34, -6], [-35, -5]]]},
            'properties': {'nome': '<Área de teste>', 'arquivado': False},
        }
        cls.propriedade = Propriedade.objects.create(
            usuario=cls.user, nome='Fazenda', latitude_sede=-5, longitude_sede=-35,
            contorno_geojson=cls.geojson,
        )
        cls.talhao = Talhao.objects.create(
            propriedade=cls.propriedade, nome='Talhão', area_m2=100, coordenadas_json=cls.geojson,
        )
        cls.plantio = Plantio.objects.create(
            talhao=cls.talhao, cultura='Milho', status='ATIVO',
            data_plantio=date(2026, 10, 15), ciclo_dias_estimado=100,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_painel_conta_irrigacoes_dos_dois_modelos_e_defensivo_uma_vez(self):
        Irrigacao.objects.create(plantio=self.plantio, duracao_minutos=45)
        Manejo.objects.create(
            plantio=self.plantio, tipo_operacao='Pulverização/Defensivo',
            produto_insumo='Produto de teste', dosagem_quantidade='1 L',
        )
        response = self.client.post(reverse('irrigacao_create'), {
            'plantio': self.plantio.pk, 'data_irrigacao': '2026-10-15',
            'hora_irrigacao': '09:00', 'duracao_horas': '1.50', 'volume_mm': '10.00',
            'observacoes': 'Rega da manhã',
        })
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(RegistroIrrigacao.objects.filter(plantio=self.plantio).count(), 1)

        painel = self.client.get(reverse('talhao_dashboard', args=[self.talhao.pk]))
        self.assertEqual(painel.context['total_irrigacoes'], 2)
        self.assertEqual(painel.context['total_defensivos'], 1)
        self.assertEqual(painel.context['total_aplicacoes'], 3)
        self.assertContains(painel, '15/10/2026 09:00')
        self.assertContains(painel, 'Rega da manhã')

    @override_settings(LANGUAGE_CODE='pt-br')
    def test_edicao_renderiza_data_no_formato_do_campo_html(self):
        response = self.client.get(reverse('plantio_update', args=[self.plantio.pk]))
        self.assertContains(response, 'type="date" name="data_plantio" value="2026-10-15"')

    def test_mapas_renderizam_geojson_como_dados_json(self):
        for url, script_id in (
            (reverse('propriedade_list'), 'propriedades-mapa-dados'),
            (reverse('plantio_detail', args=[self.plantio.pk]), 'talhao-mapa-dados'),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, f'<script id="{script_id}" type="application/json">')
                self.assertContains(response, r'\u003C\u00c1rea de teste\u003E')
                self.assertContains(response, '"arquivado": false')


    def test_lista_agrupa_cartoes_e_remove_emenda_visual_sem_alterar_registros(self):
        segundo = Plantio.objects.create(
            talhao=self.talhao, cultura=self.plantio.cultura, status=self.plantio.status,
            data_plantio=self.plantio.data_plantio, ciclo_dias_estimado=self.plantio.ciclo_dias_estimado,
        )
        Plantio.objects.create(talhao=self.talhao, cultura='Feijão', status='ATIVO')
        self.talhao.coordenadas_json = {
            'type': 'MultiPolygon',
            'coordinates': [
                [[[-35, -5], [-34.9, -5], [-34.9, -6], [-35, -6], [-35, -5]]],
                [[[-34.8999998, -5], [-34.8, -5], [-34.8, -6], [-34.8999998, -6], [-34.8999998, -5]]],
            ],
        }
        self.talhao.save(update_fields=['coordenadas_json'])

        resposta = self.client.get(reverse('plantio_list'))

        self.assertContains(resposta, '2 registros com os mesmos dados')
        for plantio in (self.plantio, segundo):
            for rota in ('plantio_detail', 'plantio_update', 'plantio_delete'):
                self.assertContains(resposta, reverse(rota, args=[plantio.pk]))
            self.assertContains(resposta, f'id="modalColherPlantio{plantio.pk}"')
        mapa, = resposta.context['talhoes_mapa']
        self.assertEqual(mapa['geojson']['type'], 'Polygon')
        self.assertEqual(len(mapa['plantios']), 2)

        afastado = Talhao.objects.create(
            propriedade=self.talhao.propriedade, nome='Partes afastadas', area_m2=100,
            coordenadas_json={
                'type': 'MultiPolygon',
                'coordinates': [
                    self.talhao.coordenadas_json['coordinates'][0],
                    [[[-34, -5], [-33, -5], [-33, -6], [-34, -6], [-34, -5]]],
                ],
            },
        )
        lista_talhoes = self.client.get(reverse('talhao_list'))
        self.assertEqual(lista_talhoes.status_code, 200)
        contornos = {
            talhao['id']: talhao['geojson']
            for talhao in json.loads(lista_talhoes.context['talhoes_json'])
        }
        self.assertEqual(contornos[self.talhao.pk]['type'], 'Polygon')
        self.assertEqual(contornos[afastado.pk]['type'], 'MultiPolygon')

        self.assertEqual(self.talhao.plantios.count(), 3)
        self.talhao.refresh_from_db()
        self.assertEqual(self.talhao.coordenadas_json['type'], 'MultiPolygon')
