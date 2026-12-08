"""
Página inexistente aberta pelo navegador volta ao dashboard com aviso, em vez
da página de erro 404 (que, com DEBUG=True, lista todas as rotas). A API
continua respondendo 404: é o contrato com o app de campo.
"""
import uuid

from django.contrib.messages import get_messages
from django.test import override_settings
from django.urls import reverse

from ..middleware import NaoEncontradoVoltaAoDashboardMiddleware as Middleware
from .base import BaseMobileApiTest


class NaoEncontradoTest(BaseMobileApiTest):

    def setUp(self):
        super().setUp()
        self.dashboard = reverse('Auth:dashboard')

    def assertVoltaAoDashboard(self, url):
        resp = self.client.get(url)
        self.assertRedirects(resp, self.dashboard, fetch_redirect_response=False)
        avisos = [str(m) for m in get_messages(resp.wsgi_request)]
        self.assertIn(Middleware.MENSAGEM, avisos)

    def test_auditoria_com_uuid_inexistente_volta_ao_dashboard(self):
        self.client.force_login(self.chefe)
        url = reverse('Auth:gerenciar_auditoria', kwargs={'id_unico': uuid.uuid4()})
        self.assertVoltaAoDashboard(url)

    def test_rota_inexistente_volta_ao_dashboard(self):
        self.client.force_login(self.chefe)
        self.assertVoltaAoDashboard('/auditorias/nao-existe/gerenciar/')

    @override_settings(DEBUG=True)
    def test_com_debug_ligado_nao_mostra_a_lista_de_rotas(self):
        self.client.force_login(self.chefe)
        resp = self.client.get('/rota-que-nao-existe/', follow=True)
        self.assertNotContains(resp, 'URLconf', status_code=200)
        self.assertEqual(resp.redirect_chain[0][0], self.dashboard)

    def test_auditoria_de_outra_equipe_tambem_e_redirecionada(self):
        # Não envolvido já era levado à lista de auditorias pela verificação de
        # escopo; o middleware não muda isso nem expõe página de erro.
        self.client.force_login(self.fora)
        url = reverse('Auth:gerenciar_auditoria', kwargs={'id_unico': self.aberta.id_unico})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertNotEqual(resp.url, url)

    def test_api_continua_404(self):
        self.client.force_login(self.chefe)
        resp = self.client.get('/api/rota-que-nao-existe/')
        self.assertEqual(resp.status_code, 404)

    def test_post_inexistente_continua_404(self):
        self.client.force_login(self.chefe)
        url = reverse('Auth:excluir_auditoria', kwargs={'id_unico': uuid.uuid4()})
        self.assertEqual(self.client.post(url).status_code, 404)
