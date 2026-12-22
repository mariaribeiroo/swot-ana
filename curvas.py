"""Ajusta duas curvas-chave às mesmas observações de cada trecho."""
from pathlib import Path
import argparse
import warnings
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit, OptimizeWarning

MIN_PARES = 8
S_MIN = 1e-6  # m/km

def curva(h, s, p, modelo):
    """Sem truncar h-h0 ou substituir declividade inválida."""
    h, s = np.asarray(h, float), np.asarray(s, float)
    q = np.full(h.shape, np.nan)
    ok = np.isfinite(h) & (h > p[1])
    if modelo == 'com_S':
        ok &= np.isfinite(s) & (s > S_MIN)
    with np.errstate(over='ignore', invalid='ignore'):
        q[ok] = p[0] * (h[ok]-p[1])**p[2]
        if modelo == 'com_S':
            q[ok] *= s[ok]**p[3]
    q[~np.isfinite(q)] = np.nan
    return q


def metricas(obs, pred):
    obs, pred = np.asarray(obs,float), np.asarray(pred,float)
    ok = np.isfinite(obs) & np.isfinite(pred)
    obs, pred = obs[ok], pred[ok]
    if not len(obs):
        return dict(n=0,r2=np.nan,nse=np.nan,rmse_m3s=np.nan,mae_m3s=np.nan,
                    vies_m3s=np.nan,pbias_pct=np.nan)
    e = pred-obs
    den = np.sum((obs-obs.mean())**2)
    r2 = 1-np.sum(e**2)/den if den>0 else np.nan
    return dict(n=len(obs),r2=r2,nse=r2,rmse_m3s=float(np.sqrt(np.mean(e**2))),
                mae_m3s=float(np.mean(abs(e))),vies_m3s=float(e.mean()),
                pbias_pct=float(-100*e.sum()/obs.sum()) if obs.sum()!=0 else np.nan)


def ajustar(base, modelo):
    """Mínimos quadrados em Q original, limites do PIBIC, múltiplos inícios.

    A busca por inícios melhora a estabilidade numérica; não remove observações.
    """
    if len(base)<MIN_PARES or base.cota_swot.nunique()<4:
        raise ValueError(f'Base insuficiente: {len(base)} pares; mínimo {MIN_PARES} e 4 cotas distintas.')
    h=base.cota_swot.to_numpy(float)
    s=base.S_modelo_m_km.to_numpy(float)
    q=base.vazao_observada.to_numpy(float)
    if q.max()<=0 or np.ptp(q)<=0:
        raise ValueError('Vazão sem variação positiva para ajuste.')
    if modelo=='com_S' and np.ptp(s)<=1e-12:
        raise ValueError('Declividade constante: expoente c não identificável.')
    lo=np.array([0.,h.min()-5.,0.]+([-5.] if modelo=='com_S' else []))
    hi=np.array([1e10,h.min()-.001,5.]+([5.] if modelo=='com_S' else []))
    melhor=None
    for distancia in [.5,2.,4.5]:
        for b0 in [1.,1.5,2.5]:
            h0=h.min()-distancia
            a0=np.median(q)/max(np.median(h-h0)**b0,1e-9)
            p0=[np.clip(a0,1e-8,1e10-1),h0,b0]+([0.] if modelo=='com_S' else [])
            def func(x,*p):
                return curva(x[0],x[1],p,modelo)
            try:
                with warnings.catch_warnings(record=True) as avisos:
                    warnings.simplefilter('always',OptimizeWarning)
                    p,cov=curve_fit(func,(h,s),q,p0=p0,bounds=(lo,hi),
                                    maxfev=30000,x_scale='jac')
                pred=curva(h,s,p,modelo)
                if not np.isfinite(pred).all():continue
                sse=float(np.sum((q-pred)**2))
                if melhor is None or sse<melhor['sse']:
                    margem=np.minimum((p-lo)/(hi-lo),(hi-p)/(hi-lo))
                    # O limite superior muito amplo de a não deve fazer um
                    # a válido, como 80, parecer encostado no zero.
                    perto=margem<1e-5
                    perto[0]=p[0]<1e-6 or p[0]>1e10*(1-1e-5)
                    nomes=['a','h0','b']+(['c'] if modelo=='com_S' else [])
                    limite=bool(perto.any())
                    melhor=dict(p=p,sse=sse,no_limite=limite,
                                parametros_no_limite=', '.join(n for n,k in zip(nomes,perto) if k),
                                avisos='; '.join(str(w.message) for w in avisos),
                                covariancia_finita=bool(np.isfinite(cov).all()))
            except (ValueError,RuntimeError,FloatingPointError):
                continue
    if melhor is None:raise ValueError('Nenhum início convergiu com previsões finitas.')
    return melhor



def executar(base, saida):
    linhas = []
    for trecho, pasta in [("original", base), ("alternativo", base / "analise_trechos_novos")]:
        raiz = pasta / "curva_chave/comparacao_filtros"
        for arq in sorted(raiz.glob("*/planilhas/*_series_final.csv")):
            serie = pd.read_csv(arq, sep=";")
            dados = serie.loc[serie.usada_ajuste_ambos.eq(True)].copy()
            h, s, q = dados.cota_swot, dados.S_modelo_m_km, dados.vazao_observada
            if not np.isfinite([h, s, q]).all() or (s <= S_MIN).any():
                raise ValueError(f"Verifique a base comum de {arq.name}")
            for modelo in ("sem_S", "com_S"):
                ajuste = ajustar(dados, modelo)
                par = ajuste["p"]
                previsao = curva(h, s, par, modelo)
                linhas.append(dict(estacao=arq.parents[1].name, trecho=trecho, modelo=modelo,
                                   a=par[0], h0=par[1], b=par[2], c=par[3] if len(par)==4 else np.nan,
                                   limites=ajuste["parametros_no_limite"], **metricas(q, previsao)))
    if not linhas:
        raise FileNotFoundError("Nenhuma série final encontrada em curva_chave/comparacao_filtros")
    pd.DataFrame(linhas).to_csv(saida / "ajustes.csv", index=False)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Diretório SWOT local")
    parser.add_argument("--saida", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    executar(args.base, args.saida)
