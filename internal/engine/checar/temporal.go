package checar

import (
	"math"
	"sort"

	"github.com/leonardo-moraes360/pixel-artist-skill/internal/engine/imagem"
)

// RelatorioFlicker mede cintilação de paleta (cores isoladas em 1 quadro e micro-oscilação em pixels estáticos).
type RelatorioFlicker struct {
	CoresIsoladas         int     `json:"cores_isoladas"`
	CoresIsoladasFrac     float64 `json:"cores_isoladas_frac"`
	PixelsEstaticosFrac   float64 `json:"pixels_estaticos_frac"`
	PixelsEstaticosMaxPar float64 `json:"pixels_estaticos_max_par"`
	Indice                float64 `json:"indice"`
	Passa                 bool    `json:"passa"`
}

// RelatorioDerivaPivo mede variação da linha dos pés (base_y) e saltos do centro de massa entre quadros adjacentes.
type RelatorioDerivaPivo struct {
	DesvioBaseYMax int     `json:"desvio_base_y_max"`
	SaltoBaseYMax  int     `json:"salto_base_y_max"`
	SaltoCentroMax float64 `json:"salto_centro_max"`
	SaltoCentroRel float64 `json:"salto_centro_rel"`
	Passa          bool    `json:"passa"`
}

// RelatorioFechamentoLoop compara o salto estrutural e de pivô entre o último quadro e o primeiro com a mediana
// dos passos internos da folha (ativado com --loop).
type RelatorioFechamentoLoop struct {
	DistanciaRetorno  float64 `json:"distancia_retorno"`
	MedianaPassos     float64 `json:"mediana_passos"`
	RazaoRetorno      float64 `json:"razao_retorno"`
	SaltoPivoRetorno  float64 `json:"salto_pivo_retorno"`
	SaltoBaseYRetorno int     `json:"salto_base_y_retorno"`
	Passa             bool    `json:"passa"`
}

// RelatorioTemporal reúne a auditoria temporal de uma spritesheet ou sequência de quadros.
type RelatorioTemporal struct {
	FlickerPaleta      RelatorioFlicker         `json:"flicker_paleta"`
	EstabilidadeArea   float64                  `json:"estabilidade_area"`
	EstabilidadeAltura float64                  `json:"estabilidade_altura"`
	DerivaPivo         RelatorioDerivaPivo      `json:"deriva_pivo"`
	FechamentoLoop     *RelatorioFechamentoLoop `json:"fechamento_loop,omitempty"`
	Passa              map[string]bool          `json:"passa"`
}

func medianaFloat(vals []float64) float64 {
	if len(vals) == 0 {
		return 0
	}
	cp := append([]float64(nil), vals...)
	sort.Float64s(cp)
	n := len(cp)
	if n%2 == 1 {
		return cp[n/2]
	}
	return 0.5 * (cp[n/2-1] + cp[n/2])
}

// distanciaEstrutural mede a fração de pixels na união das silhuetas que diferem em RGBA entre a e b.
func distanciaEstrutural(a, b *imagem.RGBA) float64 {
	if a.W != b.W || a.H != b.H {
		return 1.0
	}
	uniao, diff := 0, 0
	n := a.H * a.W
	for p := 0; p < n; p++ {
		i := p * 4
		oa := a.Pix[i+3] > 0
		ob := b.Pix[i+3] > 0
		if !oa && !ob {
			continue
		}
		uniao++
		if a.Pix[i] != b.Pix[i] || a.Pix[i+1] != b.Pix[i+1] || a.Pix[i+2] != b.Pix[i+2] || a.Pix[i+3] != b.Pix[i+3] {
			diff++
		}
	}
	if uniao == 0 {
		return 0
	}
	return float64(diff) / float64(uniao)
}

// analisarTemporal calcula flicker_paleta, estabilidade_area/altura, deriva_pivo e (se loop=true) fechamento_loop.
func analisarTemporal(quadros []*imagem.RGBA, infos []QuadroInfo, loop bool) *RelatorioTemporal {
	n := len(quadros)
	if n < 2 {
		return nil
	}

	// 1. Contagem de cores por quadro (cores isoladas que aparecem em apenas 1 quadro quando N >= 3).
	ocorrenciasCor := map[imagem.Cor]int{}
	coresPorQuadro := make([]map[imagem.Cor]bool, n)
	oklabCache := map[imagem.Cor][3]float64{}
	getOK := func(c imagem.Cor) [3]float64 {
		if l, ok := oklabCache[c]; ok {
			return l
		}
		l := imagem.OKLab(c)
		oklabCache[c] = l
		return l
	}

	var areas []int
	var alturas []float64
	var baseYs []int
	var centros [][2]float64

	for i, q := range quadros {
		vistos := map[imagem.Cor]bool{}
		for p := 0; p < q.H*q.W; p++ {
			if q.Pix[p*4+3] > 0 {
				c := imagem.Cor{q.Pix[p*4], q.Pix[p*4+1], q.Pix[p*4+2]}
				vistos[c] = true
			}
		}
		coresPorQuadro[i] = vistos
		for c := range vistos {
			ocorrenciasCor[c]++
		}
		if infos[i].Opacos > 0 {
			areas = append(areas, infos[i].Opacos)
		}
		if infos[i].Altura > 0 {
			alturas = append(alturas, float64(infos[i].Altura))
			baseYs = append(baseYs, infos[i].BaseY)
			centros = append(centros, infos[i].CentroMassa)
		}
	}

	coresUniao := len(ocorrenciasCor)
	coresIsoladas := 0
	if n >= 3 {
		for _, cnt := range ocorrenciasCor {
			if cnt == 1 {
				coresIsoladas++
			}
		}
	}
	coresIsoladasFrac := 0.0
	if coresUniao > 0 {
		coresIsoladasFrac = float64(coresIsoladas) / float64(coresUniao)
	}

	// 2. Micro-flicker em pixels interiores estáticos (opacos em ambos os quadros + vizinhança 4-conexa opaca em ambos,
	//    com mudança de cor dentro de pequena distância perceptual OKLab <= 0.045, típica de cintilação de quantização).
	const limiarMicroOK2 = 0.045 * 0.045
	microNumTotal, microDenTotal := 0, 0
	microMaxPar := 0.0
	passosStruct := make([]float64, 0, n-1)
	passosPivo := make([]float64, 0, n-1)

	for i := 0; i < n-1; i++ {
		a, b := quadros[i], quadros[i+1]
		passosStruct = append(passosStruct, distanciaEstrutural(a, b))
		if a.W == b.W && a.H == b.H && a.W >= 3 && a.H >= 3 {
			numPar, denPar := 0, 0
			for y := 1; y < a.H-1; y++ {
				for x := 1; x < a.W-1; x++ {
					// Interior estático: o pixel e seus 4 vizinhos cardinais são opacos nos dois quadros.
					if a.Alfa(y, x) == 0 || b.Alfa(y, x) == 0 ||
						a.Alfa(y-1, x) == 0 || b.Alfa(y-1, x) == 0 ||
						a.Alfa(y+1, x) == 0 || b.Alfa(y+1, x) == 0 ||
						a.Alfa(y, x-1) == 0 || b.Alfa(y, x-1) == 0 ||
						a.Alfa(y, x+1) == 0 || b.Alfa(y, x+1) == 0 {
						continue
					}
					denPar++
					pa, pb := a.I(y, x), b.I(y, x)
					ca := imagem.Cor{a.Pix[pa], a.Pix[pa+1], a.Pix[pa+2]}
					cb := imagem.Cor{b.Pix[pb], b.Pix[pb+1], b.Pix[pb+2]}
					// Cintilação de paleta: pixel estático muda para um tom muito próximo (OKLab <= 0.045)
					// ausente na paleta do quadro vizinho (distingue flicker de movimento normal dentro da mesma rampa).
					if ca != cb && (!coresPorQuadro[i][cb] || !coresPorQuadro[i+1][ca]) &&
						imagem.DistOKLab2(getOK(ca), getOK(cb)) <= limiarMicroOK2 {
						numPar++
					}
				}
			}
			microNumTotal += numPar
			microDenTotal += denPar
			if denPar > 0 {
				if f := float64(numPar) / float64(denPar); f > microMaxPar {
					microMaxPar = f
				}
			}
		}
	}
	microFrac := 0.0
	if microDenTotal > 0 {
		microFrac = float64(microNumTotal) / float64(microDenTotal)
	}
	flickerIndice := math.Max(coresIsoladasFrac, microFrac)
	// Limiares calibrados contra folhas reais de validação do v7 (<5% falso alerta) e corrupções de flicker 1 quadro (>=95% revocação).
	flickerPassa := coresIsoladasFrac <= 0.30 && microFrac <= 0.20 && microMaxPar <= 0.35

	// 3. Estabilidade de área e altura (min / max).
	estabArea := 1.0
	if len(areas) >= 2 {
		amin, amax := areas[0], areas[0]
		for _, v := range areas[1:] {
			amin = min(amin, v)
			amax = max(amax, v)
		}
		if amax > 0 {
			estabArea = float64(amin) / float64(amax)
		}
	}
	estabAltura := 1.0
	if len(alturas) >= 2 {
		hmin, hmax := alturas[0], alturas[0]
		for _, v := range alturas[1:] {
			hmin = math.Min(hmin, v)
			hmax = math.Max(hmax, v)
		}
		if hmax > 0 {
			estabAltura = hmin / hmax
		}
	}

	// 4. Deriva de pivô (base_y e centro de massa entre quadros adjacentes).
	desvioBaseY := 0
	saltoBaseYMax := 0
	if len(baseYs) >= 2 {
		bmin, bmax := baseYs[0], baseYs[0]
		for i := 1; i < len(baseYs); i++ {
			bmin = min(bmin, baseYs[i])
			bmax = max(bmax, baseYs[i])
			d := baseYs[i] - baseYs[i-1]
			if d < 0 {
				d = -d
			}
			if d > saltoBaseYMax {
				saltoBaseYMax = d
			}
		}
		desvioBaseY = bmax - bmin
	}
	saltoCentroMax := 0.0
	for i := 0; i+1 < len(centros); i++ {
		d := math.Hypot(centros[i+1][0]-centros[i][0], centros[i+1][1]-centros[i][1])
		passosPivo = append(passosPivo, d)
		if d > saltoCentroMax {
			saltoCentroMax = d
		}
	}
	alturaMed := medianaFloat(alturas)
	if alturaMed < 1 {
		alturaMed = 1
	}
	saltoCentroRel := saltoCentroMax / alturaMed
	limCentro := math.Max(4.5, 0.10*alturaMed)
	derivaPassa := desvioBaseY <= 2 && saltoCentroMax <= limCentro

	passaArea := estabArea >= 0.80
	passaAltura := estabAltura >= 0.88

	rt := &RelatorioTemporal{
		FlickerPaleta: RelatorioFlicker{
			CoresIsoladas:         coresIsoladas,
			CoresIsoladasFrac:     arred(coresIsoladasFrac, 4),
			PixelsEstaticosFrac:   arred(microFrac, 4),
			PixelsEstaticosMaxPar: arred(microMaxPar, 4),
			Indice:                arred(flickerIndice, 4),
			Passa:                 flickerPassa,
		},
		EstabilidadeArea:   arred(estabArea, 3),
		EstabilidadeAltura: arred(estabAltura, 3),
		DerivaPivo: RelatorioDerivaPivo{
			DesvioBaseYMax: desvioBaseY,
			SaltoBaseYMax:  saltoBaseYMax,
			SaltoCentroMax: arred(saltoCentroMax, 2),
			SaltoCentroRel: arred(saltoCentroRel, 3),
			Passa:          derivaPassa,
		},
		Passa: map[string]bool{
			"flicker_paleta":      flickerPassa,
			"estabilidade_area":   passaArea,
			"estabilidade_altura": passaAltura,
			"deriva_pivo":         derivaPassa,
		},
	}

	// 5. Fechamento de loop (quadro_N-1 -> quadro_0) quando --loop está ativo.
	if loop && n >= 2 {
		distRet := distanciaEstrutural(quadros[n-1], quadros[0])
		medPasso := medianaFloat(passosStruct)
		razao := 1.0
		if medPasso > 1e-6 {
			razao = distRet / medPasso
		} else if distRet > 1e-6 {
			razao = 99.0
		}
		saltoPivoRet := 0.0
		if len(centros) >= 2 {
			saltoPivoRet = math.Hypot(centros[0][0]-centros[len(centros)-1][0], centros[0][1]-centros[len(centros)-1][1])
		}
		saltoBaseRet := 0
		if len(baseYs) >= 2 {
			d := baseYs[len(baseYs)-1] - baseYs[0]
			if d < 0 {
				d = -d
			}
			saltoBaseRet = d
		}
		medPivo := medianaFloat(passosPivo)
		// Alerta quando o salto estrutural de retorno excede 2x a mediana dos passos internos (com piso de ruído 0.08),
		// ou quando o pivô no fechamento dá um salto anômalo.
		loopPassa := !(distRet > 0.08 && razao > 2.0) &&
			saltoBaseRet <= 2 &&
			!(saltoPivoRet > 3.0 && saltoPivoRet > 2.0*math.Max(medPivo, 1.0))

		rt.FechamentoLoop = &RelatorioFechamentoLoop{
			DistanciaRetorno:  arred(distRet, 4),
			MedianaPassos:     arred(medPasso, 4),
			RazaoRetorno:      arred(razao, 2),
			SaltoPivoRetorno:  arred(saltoPivoRet, 2),
			SaltoBaseYRetorno: saltoBaseRet,
			Passa:             loopPassa,
		}
		rt.Passa["fechamento_loop"] = loopPassa
	}

	return rt
}
