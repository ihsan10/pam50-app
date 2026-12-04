import { useMemo } from 'react'
import { Chart, MONO } from './Chart'
import { subtype } from '../lib/subtypes'
import type { Contribution, Reference } from '../types'

const AX = { axisLine: { lineStyle: { color: '#1b1a17' } }, axisTick: { lineStyle: { color: '#1b1a17' } }, axisLabel: { color: '#4a463f', fontFamily: MONO, fontSize: 11 }, splitLine: { lineStyle: { color: '#e4dfd1' } } }

export function SampleMap({ ref_, point, label, height = 380 }: { ref_: Reference; point?: { x: number; y: number }; label: string; height?: number }) {
  const option = useMemo(() => {
    const classes = [...new Set(ref_.pca.background.map(b => b.label))].sort()
    const ex = ref_.pca.explained
    const series: object[] = classes.map(c => ({
      name: subtype(c).name, type: 'scatter', symbolSize: 6, itemStyle: { color: subtype(c).color, opacity: 0.5 },
      data: ref_.pca.background.filter(b => b.label === c).map(b => [b.x, b.y]), emphasis: { disabled: true },
    }))
    if (point) series.push({
      name: 'This sample', type: 'scatter', symbolSize: 22, z: 10,
      itemStyle: { color: 'rgba(0,0,0,0)', borderColor: '#1b1a17', borderWidth: 3 }, data: [[point.x, point.y]],
      label: { show: true, formatter: label, position: 'top', distance: 8, fontFamily: MONO, fontSize: 11, color: '#1b1a17', backgroundColor: '#f6f3ec', padding: [2, 4] },
    })
    return {
      grid: { left: 52, right: 14, top: 34, bottom: 44 },
      legend: { top: 0, left: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 11.5, color: '#1b1a17' }, icon: 'rect' },
      tooltip: { trigger: 'item', formatter: (p: { seriesName: string }) => p.seriesName },
      xAxis: { type: 'value', name: `PC1 (${(ex[0] * 100).toFixed(0)}% of variance)`, nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: '#4a463f', fontSize: 11 }, ...AX },
      yAxis: { type: 'value', name: `PC2 (${(ex[1] * 100).toFixed(0)}%)`, nameLocation: 'middle', nameGap: 38, nameTextStyle: { color: '#4a463f', fontSize: 11 }, ...AX },
      series,
    }
  }, [ref_, point, label])
  return <Chart option={option} height={height} label="Scatter map of training samples by subtype with the active sample circled" />
}

export function ContribChart({ items, target, limit = 12, height }: { items: Contribution[]; target: string; limit?: number; height?: number }) {
  const option = useMemo(() => {
    const top = items.slice(0, limit)
    const rows = [...top].reverse()
    const color = subtype(target).color
    const maxAbs = Math.max(...top.map(t => Math.abs(t.contribution)), 0.01)
    return {
      grid: { left: 84, right: 24, top: 8, bottom: 40 },
      tooltip: {
        trigger: 'item', backgroundColor: '#f6f3ec', borderColor: '#1b1a17', textStyle: { color: '#1b1a17', fontSize: 12 },
        formatter: (p: { dataIndex: number }) => {
          const r = rows[p.dataIndex]
          return `<b style="font-family:${MONO}">${r.gene}</b> · ${r.group}<br/>Value ${r.value.toFixed(2)} (cohort median ${r.cohort_median.toFixed(2)})<br/>${r.contribution >= 0 ? 'Pushes toward' : 'Pushes away from'} ${subtype(target).name}: ${r.contribution >= 0 ? '+' : ''}${r.contribution.toFixed(2)}`
        },
      },
      xAxis: { type: 'value', min: -maxAbs * 1.15, max: maxAbs * 1.15, name: `← away from ${subtype(target).short}      toward ${subtype(target).short} →`, nameLocation: 'middle', nameGap: 26, nameTextStyle: { color: '#4a463f', fontSize: 11 }, ...AX },
      yAxis: { type: 'category', data: rows.map(r => `${r.gene} ${r.value > r.cohort_median + 0.25 ? '↑' : r.value < r.cohort_median - 0.25 ? '↓' : '·'}`), axisLine: { lineStyle: { color: '#1b1a17' } }, axisTick: { show: false }, axisLabel: { fontFamily: MONO, fontSize: 11.5, color: '#1b1a17' } },
      series: [{
        type: 'bar', barWidth: '62%',
        data: rows.map(r => ({ value: r.contribution, itemStyle: { color: r.contribution >= 0 ? color : '#fff', borderColor: r.contribution >= 0 ? color : '#76716a', borderWidth: 1.5, decal: r.contribution < 0 ? { symbol: 'rect', dashArrayX: [1, 0], dashArrayY: [2, 3], rotation: Math.PI / 4, color: '#76716a' } : undefined } })),
        markLine: { silent: true, symbol: 'none', data: [{ xAxis: 0 }], lineStyle: { color: '#1b1a17', type: 'solid', width: 1 }, label: { show: false } },
      }],
    }
  }, [items, target, limit])
  return <Chart option={option} height={height ?? Math.max(240, limit * 26 + 56)} label={`Bar chart of the genes that most influenced the ${target} score`} />
}
