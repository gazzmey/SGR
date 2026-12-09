"""
El correo del código de recuperación sale con diseño (HTML), con una
versión de texto para los lectores que no muestran HTML, y con el escudo
adjunto dentro del mismo correo.
"""

import re

from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from django.contrib.auth import get_user_model

U = get_user_model()
CORREO = "persona.registrada@ejemplo.cl"


@override_settings(SGR_MOSTRAR_CODIGO=False,
                   EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class CorreoConDiseno(TestCase):
    @classmethod
    def setUpTestData(cls):
        U.objects.create_user("registrada", CORREO, "Una-Clave-Larga-1",
                              first_name="Marcela", last_name="<b>Ríos</b>")

    def setUp(self):
        Client().post(reverse("cuenta:recuperar"), {"correo": CORREO})
        self.assertEqual(len(mail.outbox), 1)
        self.correo = mail.outbox[0]
        self.codigo = re.search(r"es (\d{6})", self.correo.body).group(1)

    def html(self):
        alternativas = dict((tipo, cuerpo) for cuerpo, tipo in self.correo.alternatives)
        self.assertIn("text/html", alternativas)
        return alternativas["text/html"]

    def test_va_al_correo_de_la_persona(self):
        self.assertEqual(self.correo.to, [CORREO])

    def test_el_html_lleva_el_mismo_codigo_que_el_texto(self):
        self.assertIn(self.codigo, self.html())

    def test_el_html_dice_cuanto_dura_y_cuantos_intentos_hay(self):
        html = self.html()
        self.assertIn("10 minutos", html)
        self.assertIn("3 intentos", html)

    def test_el_texto_simple_sigue_completo(self):
        self.assertIn("Vence en 10 minutos", self.correo.body)
        self.assertIn("Si no pediste este código", self.correo.body)

    def test_el_nombre_se_escapa_en_el_html(self):
        html = self.html()
        self.assertNotIn("<b>Ríos</b>", html)
        self.assertIn("&lt;b&gt;Ríos&lt;/b&gt;", html)

    def test_el_escudo_va_adjunto_y_no_como_enlace(self):
        html = self.html()
        self.assertIn('src="cid:escudo"', html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        mensaje = self.correo.message()
        ids = [p.get("Content-ID") for p in mensaje.walk()]
        self.assertIn("<escudo>", ids)
