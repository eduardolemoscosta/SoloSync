from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.contrib import messages
from django.db import transaction, models
from datetime import time
from decimal import Decimal
import json
from math import isfinite
from shapely import get_parts, make_valid, union_all
from shapely.errors import GEOSException
from shapely.geometry import mapping, shape
from django.utils import timezone
from .models import Propriedade, Talhao, Plantio, Manejo, Irrigacao, Ocorrencia, PerfilUsuario, RegistroIrrigacao
from .forms import PropriedadeForm, TalhaoForm, PlantioForm, ManejoForm, IrrigacaoForm, OcorrenciaForm, PerfilUsuarioForm, RegistroIrrigacaoForm
from django.contrib.auth import login


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            PerfilUsuario.objects.get_or_create(usuario=user)
            login(request, user)
            messages.success(request, 'Conta criada com sucesso! Cadastre sua primeira propriedade/fazenda.')
            return redirect('propriedade_create')
    else:
        form = UserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def configurar_propriedade(request):
    perfil, _ = PerfilUsuario.objects.get_or_create(usuario=request.user)
    if request.method == 'POST':
        form = PerfilUsuarioForm(request.POST, instance=perfil)
        if form.is_valid():
            perfil = form.save(commit=False)
            perfil.propriedade_configurada = True
            perfil.save()
            messages.success(request, 'Localização da propriedade configurada com sucesso!')
            return redirect('dashboard')
    else:
        form = PerfilUsuarioForm(instance=perfil)

    return render(request, 'core/configurar_propriedade.html', {
        'form': form,
        'perfil': perfil,
        'is_onboarding': not perfil.propriedade_configurada
    })


def geojson_objeto(valor):
    if isinstance(valor, str):
        try:
            valor = json.loads(valor)
        except ValueError:
            return None
    return valor if isinstance(valor, dict) else None


def contorno_para_mapa(valor):
    geojson = geojson_objeto(valor)
    if not geojson:
        return None

    geometria = geojson.get('geometry') if geojson.get('type') == 'Feature' else geojson
    if not isinstance(geometria, dict) or geometria.get('type') != 'MultiPolygon':
        return geojson

    try:
        partes = [
            poligono for parte in get_parts(shape(geometria))
            for poligono in get_parts(make_valid(parte))
            if poligono.geom_type == 'Polygon' and not poligono.is_empty
        ]
        if not partes:
            return geojson

        contorno = union_all(partes)
        if contorno.geom_type == 'MultiPolygon':
            # O corte no mapa remove uma faixa de aproximadamente 2 cm.
            tolerancia = 0.00000025
            fechado = contorno.buffer(tolerancia, join_style='mitre').buffer(
                -tolerancia, join_style='mitre'
            )
            if not fechado.is_empty and len(get_parts(fechado)) < len(contorno.geoms):
                contorno = contorno.union(fechado)
        return mapping(contorno)
    except (GEOSException, KeyError, TypeError, ValueError):
        return geojson


@login_required
@require_GET
def buscar_propriedades(request):
    termo = request.GET.get('q', '').strip()
    propriedades = Propriedade.objects.filter(usuario=request.user)
    if termo:
        propriedades = propriedades.filter(
            models.Q(nome__icontains=termo) |
            models.Q(cidade__icontains=termo) |
            models.Q(estado__iexact=termo)
        )
    return JsonResponse({'ids': list(propriedades.values_list('pk', flat=True))})


class PropriedadeListView(LoginRequiredMixin, ListView):
    model = Propriedade
    template_name = 'core/propriedade_list.html'
    context_object_name = 'propriedades'

    def get_queryset(self):
        return Propriedade.objects.filter(usuario=self.request.user).annotate(
            total_talhoes=models.Count('talhoes', filter=models.Q(talhoes__ativo=True))
        ).order_by('-criado_em')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['propriedades_mapa'] = [
            {
                'nome': propriedade.nome,
                'lat': propriedade.latitude_sede,
                'lng': propriedade.longitude_sede,
                'area_ha': propriedade.area_total_ha,
                'geojson': geojson_objeto(propriedade.contorno_geojson),
                'talhoes_url': f"{reverse('talhao_list')}?propriedade={propriedade.pk}",
            }
            for propriedade in context['propriedades']
        ]
        return context


class PropriedadeCreateView(LoginRequiredMixin, CreateView):
    model = Propriedade
    form_class = PropriedadeForm
    template_name = 'core/propriedade_form.html'
    success_url = reverse_lazy('propriedade_list')

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        messages.success(self.request, f'Propriedade "{form.instance.nome}" cadastrada com sucesso!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Cadastrar Nova Propriedade / Terra'
        return context


class PropriedadeUpdateView(LoginRequiredMixin, UpdateView):
    model = Propriedade
    form_class = PropriedadeForm
    template_name = 'core/propriedade_form.html'
    success_url = reverse_lazy('propriedade_list')

    def get_queryset(self):
        return Propriedade.objects.filter(usuario=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Propriedade "{form.instance.nome}" atualizada com sucesso!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Editar Propriedade: {self.object.nome}'
        return context


class PropriedadeDeleteView(LoginRequiredMixin, DeleteView):
    model = Propriedade
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('propriedade_list')

    def get_queryset(self):
        return Propriedade.objects.filter(usuario=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Propriedade excluída com sucesso.')
        return super().form_valid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'core/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        plantios = Plantio.objects.filter(talhao__propriedade__usuario=user)
        context['total_propriedades'] = Propriedade.objects.filter(usuario=user).count()
        context['plantios_ativos'] = plantios.filter(status='ATIVO').count()
        context['areas_preparo'] = plantios.filter(status='PREPARO').count()
        context['total_talhoes'] = Talhao.objects.filter(propriedade__usuario=user, ativo=True).count()
        context['plantios_andamento'] = plantios.exclude(status='FINALIZADO').order_by('-data_plantio')
        return context


class TalhaoListView(LoginRequiredMixin, ListView):
    model = Talhao
    template_name = 'core/talhao_list.html'
    context_object_name = 'talhoes'

    def get_queryset(self):
        orfaos = Talhao.objects.filter(propriedade__isnull=True)
        if orfaos.exists():
            prop_padrao, _ = Propriedade.objects.get_or_create(
                usuario=self.request.user,
                nome="Propriedade Padrão (Recuperada)",
                defaults={
                    'latitude_sede': -5.8958,
                    'longitude_sede': -35.7633,
                    'area_total_ha': 0
                }
            )
            orfaos.update(propriedade=prop_padrao)

        qs = Talhao.objects.filter(propriedade__usuario=self.request.user, ativo=True).select_related('propriedade')
        propriedade_id = self.request.GET.get('propriedade')
        if propriedade_id:
            qs = qs.filter(propriedade_id=propriedade_id)
        return qs.order_by('propriedade__nome', 'nome')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        talhoes_data = []
        for t in context['talhoes']:
            if t.coordenadas_json:
                talhoes_data.append({
                    'id': t.id,
                    'nome': t.nome,
                    'propriedade_nome': t.propriedade.nome,
                    'area': str(t.area_m2),
                    'geojson': contorno_para_mapa(t.coordenadas_json),
                })
        context['talhoes_json'] = json.dumps(talhoes_data)
        context['propriedades'] = Propriedade.objects.filter(usuario=self.request.user).order_by('nome')
        context['selected_propriedade'] = self.request.GET.get('propriedade', '')

        prop_selecionada = None
        if context['selected_propriedade']:
            prop_selecionada = context['propriedades'].filter(id=context['selected_propriedade']).first()
        elif context['propriedades'].exists():
            prop_selecionada = context['propriedades'].first()

        context['centro_mapa_lat'] = prop_selecionada.latitude_sede if prop_selecionada else -5.8958
        context['centro_mapa_lng'] = prop_selecionada.longitude_sede if prop_selecionada else -35.7633
        return context


class TalhaoCreateView(LoginRequiredMixin, CreateView):
    model = Talhao
    form_class = TalhaoForm
    template_name = 'core/talhao_form.html'
    success_url = reverse_lazy('talhao_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        propriedade_id = self.request.GET.get('propriedade')
        if propriedade_id:
            initial['propriedade'] = propriedade_id
        return initial

    def form_valid(self, form):
        prop_id = self.request.POST.get('propriedade')
        if prop_id:
            form.instance.propriedade_id = prop_id

        if not form.instance.propriedade:
            messages.error(self.request, 'Selecione uma propriedade.')
            return self.form_invalid(form)

        if form.instance.propriedade.usuario != self.request.user:
            messages.error(self.request, 'Propriedade inválida.')
            return self.form_invalid(form)
        messages.success(self.request, f'Talhão "{form.instance.nome}" criado com sucesso!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Novo Talhão'
        
        user_props = Propriedade.objects.filter(usuario=self.request.user)
        propriedades_map = {}
        propriedades_geojson = {}
        for p in user_props:
            propriedades_map[str(p.id)] = {
                'lat': p.latitude_sede,
                'lng': p.longitude_sede,
                'nome': p.nome
            }
            if p.contorno_geojson:
                propriedades_geojson[str(p.id)] = p.contorno_geojson
                
        context['propriedades_map_json'] = json.dumps(propriedades_map)
        context['propriedades_json'] = json.dumps(propriedades_geojson)

        existentes = Talhao.objects.filter(propriedade__usuario=self.request.user, ativo=True).exclude(coordenadas_json__isnull=True)
        data = [{'nome': t.nome, 'propriedade_id': t.propriedade_id, 'geojson': t.coordenadas_json} for t in existentes]
        context['talhoes_existentes_json'] = json.dumps(data)

        primeira_prop = user_props.first()
        context['default_lat'] = primeira_prop.latitude_sede if primeira_prop else -5.8958
        context['default_lng'] = primeira_prop.longitude_sede if primeira_prop else -35.7633
        return context


class TalhaoUpdateView(LoginRequiredMixin, UpdateView):
    model = Talhao
    form_class = TalhaoForm
    template_name = 'core/talhao_form.html'
    success_url = reverse_lazy('talhao_list')

    def get_queryset(self):
        return Talhao.objects.filter(propriedade__usuario=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        if form.instance.propriedade.usuario != self.request.user:
            messages.error(self.request, 'Propriedade inválida.')
            return self.form_invalid(form)
        messages.success(self.request, f'Talhão "{form.instance.nome}" atualizado com sucesso!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Editar Talhão: {self.object.nome}'
        
        user_props = Propriedade.objects.filter(usuario=self.request.user)
        propriedades_map = {}
        propriedades_geojson = {}
        for p in user_props:
            propriedades_map[str(p.id)] = {
                'lat': p.latitude_sede,
                'lng': p.longitude_sede,
                'nome': p.nome
            }
            if p.contorno_geojson:
                propriedades_geojson[str(p.id)] = p.contorno_geojson
                
        context['propriedades_map_json'] = json.dumps(propriedades_map)
        context['propriedades_json'] = json.dumps(propriedades_geojson)

        existentes = Talhao.objects.filter(propriedade__usuario=self.request.user, ativo=True).exclude(pk=self.object.pk).exclude(coordenadas_json__isnull=True)
        data = [{'nome': t.nome, 'propriedade_id': t.propriedade_id, 'geojson': t.coordenadas_json} for t in existentes]
        context['talhoes_existentes_json'] = json.dumps(data)

        context['default_lat'] = self.object.propriedade.latitude_sede
        context['default_lng'] = self.object.propriedade.longitude_sede
        return context


class TalhaoDeleteView(LoginRequiredMixin, DeleteView):
    model = Talhao
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('talhao_list')

    def get_queryset(self):
        return Talhao.objects.filter(propriedade__usuario=self.request.user)


@login_required
@require_POST
def unir_talhoes(request):
    talhao_ids = request.POST.getlist('talhoes_ids')
    novo_nome = request.POST.get('novo_nome')
    tipo_solo = request.POST.get('tipo_solo', 'Misto')
    observacoes = request.POST.get('observacoes', '')

    if len(talhao_ids) < 2:
        messages.error(request, 'Selecione pelo menos 2 talhões para unir.')
        return redirect('talhao_list')

    try:
        with transaction.atomic():
            originais = Talhao.objects.filter(id__in=talhao_ids, propriedade__usuario=request.user)
            talhoes = list(originais.select_for_update(of=('self',)).order_by('pk'))
            if len(talhoes) != len(talhao_ids):
                messages.error(request, 'Talhões inválidos ou não pertencem a você.')
                return redirect('talhao_list')

            propriedade_origem = talhoes[0].propriedade
            if any(t.propriedade_id != propriedade_origem.pk for t in talhoes):
                messages.error(request, 'Só é possível unir talhões que pertencem à mesma propriedade.')
                return redirect('talhao_list')

            area_total = sum(t.area_m2 for t in talhoes)
            
            multipolygon_coords = []
            for t in talhoes:
                if t.coordenadas_json:
                    try:
                        coord_dict = t.coordenadas_json if isinstance(t.coordenadas_json, dict) else json.loads(t.coordenadas_json)
                        geom = coord_dict.get('geometry') if coord_dict.get('type') == 'Feature' else coord_dict
                        
                        geom_type = geom.get('type')
                        coords = geom.get('coordinates', [])
                        
                        if geom_type == 'Polygon':
                            multipolygon_coords.append(coords)
                        elif geom_type == 'MultiPolygon':
                            multipolygon_coords.extend(coords)
                    except Exception:
                        pass
            
            merged_geojson = None
            if multipolygon_coords:
                merged_geojson = {
                    "type": "Feature",
                    "geometry": {
                        "type": "MultiPolygon",
                        "coordinates": multipolygon_coords
                    },
                    "properties": {}
                }

            novo_talhao = Talhao(
                propriedade=propriedade_origem,
                nome=novo_nome,
                area_m2=area_total,
                tipo_solo=tipo_solo,
                observacoes=observacoes,
                coordenadas_json=merged_geojson
            )
            novo_talhao.save()
            
            Plantio.objects.filter(talhao__in=talhoes).update(talhao=novo_talhao)
            originais.delete()
            
            messages.success(request, f'Sucesso: "{novo_nome}" criado com {area_total} m² na propriedade {propriedade_origem.nome}.')
            
    except Exception as e:
        messages.error(request, f'Falha ao mesclar talhões no banco de dados: {str(e)}')

    return redirect('talhao_list')


def poligono_do_corte(valor):
    geojson = geojson_objeto(valor)
    if not geojson:
        return None

    geometria = geojson.get('geometry') if geojson.get('type') == 'Feature' else geojson
    if not isinstance(geometria, dict) or geometria.get('type') != 'Polygon':
        return None

    aneis = geometria.get('coordinates')
    if not isinstance(aneis, list) or not aneis:
        return None
    for anel in aneis:
        if not isinstance(anel, list) or len(anel) < 4 or anel[0] != anel[-1]:
            return None
        for ponto in anel:
            if not isinstance(ponto, list) or len(ponto) != 2:
                return None
            longitude, latitude = ponto
            if (
                type(longitude) not in (int, float) or not -180 <= longitude <= 180
                or type(latitude) not in (int, float) or not -90 <= latitude <= 90
            ):
                return None
        if len({tuple(ponto) for ponto in anel}) < 3:
            return None

    return {'type': 'Polygon', 'coordinates': aneis}


def salvar_divisao_talhao(request, pk, nomes, areas, geojsons=None):
    if not pk or len(nomes) < 2 or len(nomes) != len(areas) or (
        geojsons is not None and len(geojsons) != len(nomes)
    ):
        messages.error(request, 'Informe os dados completos de pelo menos duas frações.')
        return redirect('talhao_list')

    nomes = [nome.strip() for nome in nomes]
    limite_nome = Talhao._meta.get_field('nome').max_length
    if any(not nome or len(nome) > limite_nome for nome in nomes):
        messages.error(request, 'Informe um nome de até 100 caracteres para cada fração.')
        return redirect('talhao_list')

    try:
        pk = int(pk)
        areas = [float(area) for area in areas]
    except (TypeError, ValueError):
        messages.error(request, 'Talhão ou valores de área inválidos.')
        return redirect('talhao_list')

    if any(not isfinite(area) or area <= 0 for area in areas):
        messages.error(request, 'A área de cada fração deve ser maior que zero.')
        return redirect('talhao_list')

    if geojsons is not None:
        geojsons = [poligono_do_corte(valor) for valor in geojsons]
        if any(geojson is None for geojson in geojsons):
            messages.error(request, 'Informe um polígono válido para cada fração.')
            return redirect('talhao_list')

    with transaction.atomic():
        talhao = get_object_or_404(
            Talhao.objects.select_for_update(of=('self',)),
            pk=pk, propriedade__usuario=request.user, ativo=True,
        )
        if abs(sum(areas) - talhao.area_m2) > 0.005001:
            messages.error(request, 'A soma das áreas das frações deve ser igual à área original do talhão.')
            return redirect('talhao_list')

        if geojsons is None:
            geojsons = [talhao.coordenadas_json] * len(nomes)
        plantios_em_andamento = list(
            talhao.plantios.filter(status__in=['PREPARO', 'ATIVO', 'COLHEITA']).order_by('pk')
        )
        # A primeira fração mantém os registros anteriores à divisão.
        talhao.nome = nomes[0]
        talhao.area_m2 = areas[0]
        talhao.coordenadas_json = geojsons[0]
        talhao.save(update_fields=['nome', 'area_m2', 'coordenadas_json'])

        for nome, area, geojson in zip(nomes[1:], areas[1:], geojsons[1:], strict=True):
            fracao = Talhao.objects.create(
                propriedade=talhao.propriedade,
                nome=nome,
                area_m2=area,
                tipo_solo=talhao.tipo_solo,
                sistema_irrigacao=talhao.sistema_irrigacao,
                coordenadas_json=geojson,
                observacoes=talhao.observacoes,
            )
            Plantio.objects.bulk_create([
                Plantio(
                    talhao=fracao,
                    cultura=plantio.cultura,
                    variedade=plantio.variedade,
                    data_plantio=plantio.data_plantio,
                    ciclo_dias_estimado=plantio.ciclo_dias_estimado,
                    status=plantio.status,
                )
                for plantio in plantios_em_andamento
            ])

    messages.success(request, f'Talhão dividido em {len(nomes)} frações.')
    return redirect('talhao_list')


@login_required
@require_POST
def dividir_talhao(request, pk):
    return salvar_divisao_talhao(
        request, pk, request.POST.getlist('fracao_nome[]'), request.POST.getlist('fracao_area[]')
    )


@login_required
@require_POST
def dividir_talhao_mapa(request):
    return salvar_divisao_talhao(
        request,
        request.POST.get('talhao_id'),
        request.POST.getlist('corte_nomes[]'),
        request.POST.getlist('corte_areas[]'),
        request.POST.getlist('corte_geojsons[]'),
    )


@login_required
@require_POST
def registrar_colheita(request, pk):
    plantio = get_object_or_404(Plantio, pk=pk, talhao__propriedade__usuario=request.user)
    
    data_colheita = request.POST.get('data_colheita')
    quantidade = request.POST.get('quantidade', '')
    destino = request.POST.get('destino_talhao')
    observacoes = request.POST.get('observacoes', '')

    try:
        with transaction.atomic():
            if destino in dict(Plantio.STATUS_CHOICES):
                plantio.status = destino
                plantio.save()

            if data_colheita:
                from datetime import datetime
                Manejo.objects.create(
                    plantio=plantio,
                    data=datetime.strptime(data_colheita, '%Y-%m-%d').date(),
                    tipo_operacao='Colheita',
                    produto_insumo='Produção colhida',
                    dosagem_quantidade=quantidade,
                    observacoes=observacoes
                )

        messages.success(request, f'Colheita registrada com sucesso para o plantio de {plantio.cultura}!')
    except Exception as e:
        messages.error(request, f'Erro ao registrar colheita: {str(e)}')

    return redirect('plantio_list')


class PlantioListView(LoginRequiredMixin, ListView):
    model = Plantio
    template_name = 'core/plantio_list.html'
    context_object_name = 'plantios'

    def get_queryset(self):
        return Plantio.objects.filter(talhao__propriedade__usuario=self.request.user).select_related('talhao', 'talhao__propriedade')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        grupos = {}
        for plantio in context['plantios']:
            chave = (
                plantio.talhao_id, plantio.cultura, plantio.variedade, plantio.data_plantio,
                plantio.ciclo_dias_estimado, plantio.status,
            )
            grupos.setdefault(chave, []).append(plantio)
        context['grupos_plantios'] = grupos.values()

        mapa_por_talhao = {}
        for grupo in grupos.values():
            plantio = grupo[0]
            if not plantio.talhao.coordenadas_json:
                continue
            if plantio.talhao_id not in mapa_por_talhao:
                mapa_por_talhao[plantio.talhao_id] = {
                    'nome': f'{plantio.talhao.nome} ({plantio.talhao.propriedade.nome})',
                    'geojson': contorno_para_mapa(plantio.talhao.coordenadas_json),
                    'plantios': [],
                }
            mapa_por_talhao[plantio.talhao_id]['plantios'].append({
                'cultura': plantio.cultura or 'Cultura não informada',
                'status': plantio.get_status_display(),
                'variedade': plantio.variedade or 'Não informada',
                'data': plantio.data_plantio.strftime('%d/%m/%Y') if plantio.data_plantio else 'Não definida',
                'ciclo': plantio.ciclo_dias_estimado,
                'progresso': plantio.porcentagem_progresso(),
            })
        context['talhoes_mapa'] = list(mapa_por_talhao.values())

        primeira_prop = Propriedade.objects.filter(usuario=self.request.user).first()
        context['default_lat'] = primeira_prop.latitude_sede if primeira_prop else -5.8958
        context['default_lng'] = primeira_prop.longitude_sede if primeira_prop else -35.7633
        return context


class PlantioDetailView(LoginRequiredMixin, DetailView):
    model = Plantio
    template_name = 'core/plantio_detail.html'
    context_object_name = 'plantio'

    def get_queryset(self):
        return Plantio.objects.filter(talhao__propriedade__usuario=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        manejos = list(self.object.manejos.all())
        irrigacoes = list(self.object.irrigacoes.all())
        ocorrencias = list(self.object.ocorrencias.all())
        historico = []
        for m in manejos: historico.append({'data': m.data, 'tipo': 'Manejo: ' + m.tipo_operacao, 'detalhe': f"{m.produto_insumo} - {m.dosagem_quantidade}"})
        for i in irrigacoes: historico.append({'data': i.data_hora.date(), 'tipo': 'Irrigação', 'detalhe': f"{i.duracao_minutos} min - {i.lamina_ou_volume or ''}"})
        for o in ocorrencias: historico.append({'data': o.data, 'tipo': 'Ocorrência: ' + o.tipo, 'detalhe': o.descricao})
        historico.sort(key=lambda x: x['data'], reverse=True)
        context['historico'] = historico
        context['talhao_mapa'] = geojson_objeto(self.object.talhao.coordenadas_json)
        return context


class PlantioCreateView(LoginRequiredMixin, CreateView):
    model = Plantio
    form_class = PlantioForm
    template_name = 'core/form_generic.html'
    success_url = reverse_lazy('plantio_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Novo Plantio'
        return context


class PlantioUpdateView(LoginRequiredMixin, UpdateView):
    model = Plantio
    form_class = PlantioForm
    template_name = 'core/form_generic.html'
    success_url = reverse_lazy('plantio_list')

    def get_queryset(self):
        return Plantio.objects.filter(talhao__propriedade__usuario=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Editar Plantio'
        return context


class PlantioDeleteView(LoginRequiredMixin, DeleteView):
    model = Plantio
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('plantio_list')

    def get_queryset(self):
        return Plantio.objects.filter(talhao__propriedade__usuario=self.request.user)


class ManejoCreateView(LoginRequiredMixin, CreateView):
    model = Manejo
    form_class = ManejoForm
    template_name = 'core/form_generic.html'
    success_url = reverse_lazy('dashboard')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Registrar Manejo'
        return context


class IrrigacaoCreateView(LoginRequiredMixin, CreateView):
    model = Irrigacao
    form_class = IrrigacaoForm
    template_name = 'core/form_generic.html'
    success_url = reverse_lazy('dashboard')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Registrar Irrigação'
        return context


class OcorrenciaCreateView(LoginRequiredMixin, CreateView):
    model = Ocorrencia
    form_class = OcorrenciaForm
    template_name = 'core/form_generic.html'
    success_url = reverse_lazy('dashboard')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Registrar Ocorrência'
        return context


@login_required
def talhao_dashboard(request, pk):
    talhao = get_object_or_404(Talhao, pk=pk, propriedade__usuario=request.user)
    todos_talhoes = Talhao.objects.filter(propriedade=talhao.propriedade, ativo=True).order_by('nome')

    plantio_ativo = Plantio.objects.filter(
        talhao=talhao,
        status__in=['ATIVO', 'PREPARO', 'COLHEITA']
    ).order_by('-id').first()

    plantios_historico = Plantio.objects.filter(talhao=talhao).order_by('-data_plantio', '-id')

    manejos = Manejo.objects.filter(plantio__talhao=talhao).select_related('plantio').order_by('-data', '-id')
    irrigacoes = Irrigacao.objects.filter(plantio__talhao=talhao).select_related('plantio').order_by('-data_hora', '-id')
    ocorrencias = Ocorrencia.objects.filter(plantio__talhao=talhao).select_related('plantio').order_by('-data', '-id')

    registros_irrigacao = list(
        RegistroIrrigacao.objects.filter(plantio__talhao=talhao).select_related('plantio')
    )
    total_irrigacoes = len(irrigacoes) + len(registros_irrigacao)
    total_adubacoes = manejos.filter(tipo_operacao__icontains='Adubação').count()
    total_defensivos = manejos.filter(
        models.Q(tipo_operacao__icontains='Pulverização') | models.Q(tipo_operacao__icontains='Defensivo')
    ).count()
    total_ocorrencias = ocorrencias.count()
    total_aplicacoes = total_irrigacoes + manejos.count()

    timeline_manejos = []
    for m in manejos:
        badge_class = "bg-primary"
        icon_class = "bi-gear-fill"
        tipo_lower = m.tipo_operacao.lower()
        if "adubação" in tipo_lower:
            badge_class = "bg-success"
            icon_class = "bi-droplet-half"
        elif "pulverização" in tipo_lower or "defensivo" in tipo_lower:
            badge_class = "bg-danger"
            icon_class = "bi-shield-shaded"
        elif "colheita" in tipo_lower:
            badge_class = "bg-warning text-dark"
            icon_class = "bi-basket2-fill"
        elif "poda" in tipo_lower or "capina" in tipo_lower:
            badge_class = "bg-secondary"
            icon_class = "bi-scissors"

        timeline_manejos.append({
            'data': m.data,
            'data_display': m.data.strftime('%d/%m/%Y'),
            'tipo_categoria': 'Manejo',
            'tipo_operacao': m.tipo_operacao,
            'produto_insumo': m.produto_insumo,
            'dosagem': m.dosagem_quantidade,
            'observacoes': m.observacoes,
            'cultura': m.plantio.cultura if m.plantio else "-",
            'badge_class': badge_class,
            'icon_class': icon_class
        })

    for irr in irrigacoes:
        data_hora = timezone.localtime(irr.data_hora)
        timeline_manejos.append({
            'data': data_hora.date(),
            'hora': data_hora.time(),
            'data_display': data_hora.strftime('%d/%m/%Y %H:%M'),
            'tipo_categoria': 'Irrigação',
            'tipo_operacao': 'Irrigação',
            'produto_insumo': f"Lâmina/Volume: {irr.lamina_ou_volume or 'Convencional'}",
            'dosagem': f"{irr.duracao_minutos} min",
            'observacoes': irr.observacoes,
            'cultura': irr.plantio.cultura if irr.plantio else "-",
            'badge_class': 'bg-info text-dark',
            'icon_class': 'bi-droplet-fill'
        })

    for registro in registros_irrigacao:
        volume = f'{registro.volume_mm} mm' if registro.volume_mm is not None else '—'
        duracao = f'{registro.duracao_horas} h' if registro.duracao_horas is not None else '—'
        timeline_manejos.append({
            'data': registro.data_irrigacao,
            'hora': registro.hora_irrigacao,
            'data_display': f'{registro.data_irrigacao:%d/%m/%Y} {registro.hora_irrigacao:%H:%M}',
            'tipo_categoria': 'Irrigação',
            'tipo_operacao': 'Irrigação',
            'produto_insumo': f'Lâmina/Volume: {volume}',
            'dosagem': duracao,
            'observacoes': registro.observacoes,
            'cultura': registro.plantio.cultura,
            'badge_class': 'bg-info text-dark',
            'icon_class': 'bi-droplet-fill',
        })

    timeline_manejos.sort(
        key=lambda item: (item['data'], item.get('hora', time.min)), reverse=True
    )

    area_ha = round(float(talhao.area_m2) / 10000.0, 2)

    if plantio_ativo:
        if plantio_ativo.status == 'ATIVO':
            status_display = 'Ativo'
            status_badge_class = 'bg-success'
        elif plantio_ativo.status == 'PREPARO':
            status_display = 'Preparo'
            status_badge_class = 'bg-warning text-dark'
        elif plantio_ativo.status == 'COLHEITA':
            status_display = 'Em Colheita'
            status_badge_class = 'bg-info text-dark'
        else:
            status_display = plantio_ativo.get_status_display()
            status_badge_class = 'bg-secondary'
    else:
        status_display = 'Sem Plantio'
        status_badge_class = 'bg-secondary'

    talhao_geojson = None
    if talhao.coordenadas_json:
        if isinstance(talhao.coordenadas_json, dict):
            talhao_geojson = json.dumps(talhao.coordenadas_json)
        else:
            talhao_geojson = str(talhao.coordenadas_json)

    context = {
        'talhao': talhao,
        'propriedade': talhao.propriedade,
        'todos_talhoes': todos_talhoes,
        'plantio_ativo': plantio_ativo,
        'status_display': status_display,
        'status_badge_class': status_badge_class,
        'area_ha': area_ha,
        'total_irrigacoes': total_irrigacoes,
        'total_adubacoes': total_adubacoes,
        'total_defensivos': total_defensivos,
        'total_ocorrencias': total_ocorrencias,
        'total_aplicacoes': total_aplicacoes,
        'timeline_manejos': timeline_manejos,
        'ocorrencias': ocorrencias,
        'plantios_historico': plantios_historico,
        'talhao_geojson': talhao_geojson,
        'default_lat': talhao.propriedade.latitude_sede,
        'default_lng': talhao.propriedade.longitude_sede,
    }
    return render(request, 'core/talhao_dashboard.html', context)

@login_required
def nova_irrigacao(request):
    if request.method == 'POST':
        form = RegistroIrrigacaoForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Irrigação registrada com sucesso!')
            return redirect('dashboard')
    else:
        form = RegistroIrrigacaoForm(user=request.user)
    
    return render(request, 'core/irrigacao_form.html', {'form': form, 'title': 'Nova Irrigação'})

