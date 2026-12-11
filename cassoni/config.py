# -*- coding: utf-8 -*-
"""Configuración del pipeline — selectora de entorno (staging | producción)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit


def _load_env_file(path: Path) -> dict:
    """Lee un .env simple (K=V, comentarios con #). No sobrescribe lo ya en os.environ."""
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        # soporta CLAVE="valor" con/quotes
        k, v = s.split("=", 1)
        v = v.strip()
        # comentario al final de la línea ("50   # piso"): fuera, salvo entre comillas
        if not v.startswith(('"', "'")) and " #" in v:
            v = v.split(" #", 1)[0].strip()
        v = v.strip('"').strip("'")
        if k not in os.environ:
            out[k.strip()] = v
    return out


VALID_ENVS = ("staging", "prod")
# hosts de la tienda REAL: un .env de staging que apunte acá escribiría en
# producción creyendo que está en staging (pasó: preflight del 2-nov con
# env=staging y base=https://cassoni.com). Se sobreescribe con CASSONI_PROD_HOSTS.
PROD_HOSTS_DEFAULT = ("cassoni.com", "www.cassoni.com")


@dataclass
class Config:
    env: str = "staging"                       # staging | prod
    dry_run: bool = True                       # True = no toca WooCommerce
    db_url: str = "sqlite:///./cassoni.db"     # SQLite dev / PostgreSQL prod
    # --- WooCommerce ---
    wc_base: str = ""
    wc_key: str = ""
    wc_secret: str = ""
    # --- GSC ---
    gsc_service_account_file: str = ""
    gsc_site: str = "sc-domain:cassoni.com"
    # --- DataForSEO ---
    dfs_login: str = ""
    dfs_password: str = ""
    dfs_max_requests_min: int = 12
    dfs_retries: int = 3
    dfs_bulk_size: int = 1000
    dfs_location_code: int = 2840              # EE.UU. (la tienda es en inglés)
    dfs_language_code: str = "en"
    dfs_min_volume: int = 50                   # piso de volumen mensual (SEO, 3-nov)
    dfs_cache_dias: int = 30                   # el volumen es mensual
    dfs_presupuesto_usd: float = 0.0          # tope de gasto por corrida (0 = sin tope)
    dfs_saldo_minimo: float = 5.0             # nunca bajar el saldo de la cuenta de esto
    dfs_competidores: str = "siempre"          # siempre | si_faltan (keywords de competidores)
    # reescritura (plantilla del SEO, 6-nov-2026) | quirurgica (flujo v2: H1
    # '{Nombre} by {Marca}' + una oración por keyword, 80% del original intacto)
    modo_descripcion: str = "reescritura"
    dfs_intencion: bool = True                 # mirar qué muestra Google antes de elegir
    # keywords: 'seo' = imita las elecciones del documento del SEO (6-nov) con sus
    # fichas como ejemplos; 'filtros' = reglas de volumen/intención (v3.2)
    modo_keywords: str = "reglas"
    # relleno pago cuando la ficha no llega a 3 keywords (9-dic: en las 10 fichas de Alex
    # ninguna keyword suya salió de un relleno pago):
    #   marca_modelo = UNA consulta «marca modelo», solo si la ficha quedó con menos de
    #                  `relleno_si_menos_de` keywords (por defecto: con ninguna)
    #   sugerencias  = dos consultas (modelo + tipo, marca + modelo) si no llega a 3
    #   competencia | ninguno
    relleno_keywords: str = "marca_modelo"
    relleno_si_menos_de: int = 1
    # «url_vieja,url_nueva» por línea: Search Console suma las búsquedas de la dirección
    # vieja (fichas que se redirigen) a las de la ficha (9-dic)
    redirecciones: str = ""
    lote_paralelo: int = 1             # fichas redactadas a la vez en un lote en seco
    # 9-dic: que las keywords sean de ESTE producto (cassoni/relacion.py)
    # H1 decididos por el equipo SEO, ficha por ficha (D-034)
    h1_equipo: str = str(Path(__file__).resolve().parent.parent / "config" / "h1-equipo.txt")
    keywords_prohibidas: str = str(Path(__file__).resolve().parent.parent / "config"
                                   / "keywords-prohibidas.txt")
    control_keywords_llm: bool = True
    # 11-dic (Alex): el H1 nunca queda en modelo + tipo; suma un rasgo de la ficha
    h1_siempre_rasgo: bool = True
    # D-035: fichas de toda la tienda que pueden llevar la misma genérica (0 = sin registro)
    tope_genericas: int = 1  # una pregunta corta a DeepSeek por ficha
    h1_umbral_nombre: int = 1000      # búsquedas/mes para que el nombre solo alcance (Alex, 17-nov)
    referencia_seo: str = str(Path(__file__).resolve().parent.parent / "evidencia"
                              / "referencia-seo.json")
    # --- LLM ---
    llm_base_url: str = ""                     # OpenAI-compatible endpoint
    llm_api_key: str = ""
    llm_editor_model: str = ""
    llm_validator_model: str = ""
    # modelos 'claude-*' van por el SDK de Anthropic; sin clave acá, el SDK la toma
    # de ANTHROPIC_API_KEY o del perfil de `ant auth login`
    anthropic_api_key: str = ""
    anthropic_effort: str = "medium"           # low | medium | high (Sonnet 5.5)
    # --- Scheduler ---
    workday_start: int = 9
    workday_end: int = 18
    pause_min_s: int = 30
    pause_max_s: int = 300
    daily_target: int = 10                     # pizarra: 5-10 fichas por día
    prod_hosts: tuple = PROD_HOSTS_DEFAULT

    @staticmethod
    def load(env: str = "staging", dry_run: bool | None = None,
             env_file: str | Path | None = None) -> "Config":
        """Construye la config para un entorno. Lee <env_file> (default .env.<env>)
        y luego os.environ (que manda)."""
        if env not in VALID_ENVS:
            raise ValueError(f"env inválido: {env!r} (use {VALID_ENVS})")
        base = Path(env_file) if env_file else Path(f".env.{env}")
        data = _load_env_file(base)

        def g(key: str, default: str = "") -> str:
            return os.environ.get(key) or data.get(key) or default

        c = Config(env=env)
        c.dry_run = True if dry_run is None else dry_run
        c.db_url = g("CASSONI_DB_URL", c.db_url)
        c.wc_base = g("CASSONI_WC_BASE")
        c.wc_key = g("CASSONI_WC_KEY")
        c.wc_secret = g("CASSONI_WC_SECRET")
        c.gsc_service_account_file = g("CASSONI_GSC_SERVICE_ACCOUNT_FILE")
        c.gsc_site = g("CASSONI_GSC_SITE", c.gsc_site)
        c.dfs_login = g("CASSONI_DFS_LOGIN")
        c.dfs_password = g("CASSONI_DFS_PASSWORD")
        c.llm_base_url = g("CASSONI_LLM_BASE_URL")
        c.llm_api_key = g("CASSONI_LLM_API_KEY")
        c.llm_editor_model = g("CASSONI_LLM_EDITOR_MODEL")
        c.llm_validator_model = g("CASSONI_LLM_VALIDATOR_MODEL")
        # las rutas relativas del .env se resuelven contra la carpeta del .env, no
        # contra el cwd: si no, correr el CLI desde otro lado rompe GSC y parte la DB
        base_dir = base.resolve().parent if base.exists() else Path.cwd()
        if c.gsc_service_account_file and not Path(c.gsc_service_account_file).is_absolute():
            cand = base_dir / c.gsc_service_account_file
            if cand.exists() or base.exists():
                c.gsc_service_account_file = str(cand)
        if c.db_url.startswith("sqlite:///./") or c.db_url.startswith("sqlite:///"):
            resto = c.db_url[len("sqlite:///"):]
            if resto.startswith("./") or (resto and not resto.startswith("/")):
                ruta = (base_dir / resto.lstrip("./")).resolve()
                c.db_url = f"sqlite:///{ruta.as_posix()}"
        for campo, clave in (("dfs_max_requests_min", "CASSONI_DFS_MAX_REQ_MIN"),
                             ("dfs_location_code", "CASSONI_DFS_LOCATION"),
                             ("dfs_min_volume", "CASSONI_DFS_MIN_VOLUMEN"),
                             ("dfs_cache_dias", "CASSONI_DFS_CACHE_DIAS"),
                             ("daily_target", "CASSONI_FICHAS_POR_DIA")):
            try:
                setattr(c, campo, int(g(clave) or getattr(c, campo)))
            except ValueError:
                pass
        c.dfs_language_code = g("CASSONI_DFS_LANGUAGE", c.dfs_language_code)
        c.dfs_competidores = g("CASSONI_DFS_COMPETIDORES", c.dfs_competidores)
        c.modo_descripcion = g("CASSONI_MODO_DESCRIPCION", c.modo_descripcion)
        c.modo_keywords = g("CASSONI_MODO_KEYWORDS", c.modo_keywords)
        c.anthropic_api_key = g("CASSONI_ANTHROPIC_API_KEY", c.anthropic_api_key)
        c.anthropic_effort = g("CASSONI_ANTHROPIC_EFFORT", c.anthropic_effort)
        c.h1_umbral_nombre = int(g("CASSONI_H1_UMBRAL_NOMBRE", c.h1_umbral_nombre))
        c.relleno_keywords = g("CASSONI_RELLENO_KEYWORDS", c.relleno_keywords)
        if c.relleno_keywords not in ("marca_modelo", "sugerencias", "competencia", "ninguno"):
            raise ValueError(f"CASSONI_RELLENO_KEYWORDS inválido: {c.relleno_keywords!r}")
        c.redirecciones = g("CASSONI_REDIRECCIONES", c.redirecciones)
        if c.redirecciones and not Path(c.redirecciones).is_absolute():
            c.redirecciones = str(base_dir / c.redirecciones)
        for campo, clave in (("relleno_si_menos_de", "CASSONI_RELLENO_SI_MENOS_DE"),
                             ("lote_paralelo", "CASSONI_LOTE_PARALELO")):
            try:
                setattr(c, campo, max(1 if campo == "lote_paralelo" else 0,
                                      int(g(clave) or getattr(c, campo))))
            except ValueError:
                pass
        if c.modo_keywords not in ("reglas", "seo", "filtros"):
            raise ValueError(f"CASSONI_MODO_KEYWORDS inválido: {c.modo_keywords!r}")
        c.referencia_seo = g("CASSONI_REFERENCIA_SEO", c.referencia_seo)
        if c.modo_descripcion not in ("reescritura", "quirurgica"):
            raise ValueError(f"CASSONI_MODO_DESCRIPCION inválido: {c.modo_descripcion!r} "
                             f"(use reescritura o quirurgica)")
        c.dfs_intencion = g("CASSONI_DFS_INTENCION", "1") not in ("0", "no", "false")
        c.h1_equipo = g("CASSONI_H1_EQUIPO", c.h1_equipo)
        if c.h1_equipo and not Path(c.h1_equipo).is_absolute():
            c.h1_equipo = str(base_dir / c.h1_equipo)
        c.keywords_prohibidas = g("CASSONI_KEYWORDS_PROHIBIDAS", c.keywords_prohibidas)
        if c.keywords_prohibidas and not Path(c.keywords_prohibidas).is_absolute():
            c.keywords_prohibidas = str(base_dir / c.keywords_prohibidas)
        c.control_keywords_llm = g("CASSONI_CONTROL_KEYWORDS_LLM", "1") not in ("0", "no", "false")
        c.h1_siempre_rasgo = g("CASSONI_H1_SIEMPRE_RASGO", "1") not in ("0", "no", "false")
        c.tope_genericas = int(g("CASSONI_TOPE_GENERICAS", str(c.tope_genericas)) or 0)
        try:
            c.dfs_presupuesto_usd = float(g("CASSONI_DFS_PRESUPUESTO_USD") or 0)
            c.dfs_saldo_minimo = float(g("CASSONI_DFS_SALDO_MINIMO", str(c.dfs_saldo_minimo)) or 0)
        except ValueError:
            pass
        hosts = g("CASSONI_PROD_HOSTS")
        if hosts:
            c.prod_hosts = tuple(h.strip().lower() for h in hosts.split(",") if h.strip())
        return c

    @property
    def wc_host(self) -> str:
        return (urlsplit(self.wc_base).hostname or "").lower()

    def validate(self) -> list[str]:
        """Devuelve la lista de campos faltantes (vacío = todo ok)."""
        missing = []
        if not self.wc_base:
            missing.append("CASSONI_WC_BASE")
        if not self.wc_key or not self.wc_secret:
            missing.append("CASSONI_WC_KEY/SECRET")
        if not self.gsc_service_account_file:
            missing.append("CASSONI_GSC_SERVICE_ACCOUNT_FILE")
        if not self.dfs_login or not self.dfs_password:
            missing.append("CASSONI_DFS_LOGIN/PASSWORD")
        if not self.llm_base_url or not self.llm_api_key or not self.llm_editor_model:
            missing.append("CASSONI_LLM_* (base/key/editor_model)")
        if self.env == "staging" and self.wc_host in self.prod_hosts:
            missing.append(f"CASSONI_WC_BASE: env=staging apunta a PRODUCCIÓN "
                           f"({self.wc_host}); usá --env prod o una base de staging")
        return missing

    @property
    def write_enabled(self) -> bool:
        """El pipeline solo puede escribir en WooCommerce si NO es dry_run."""
        return not self.dry_run

    def __repr__(self) -> str:  # no expone secretos
        return (f"Config(env={self.env!r}, dry_run={self.dry_run}, "
                f"wc_base={self.wc_base or '<set>'}.., db={self.db_url.split('//')[0]}://)")