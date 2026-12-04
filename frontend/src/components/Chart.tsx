import { useEffect, useRef } from 'react'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, ScatterChart } from 'echarts/charts'
import { GridComponent, LegendComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([BarChart, LineChart, ScatterChart, GridComponent, LegendComponent, MarkLineComponent, TooltipComponent, CanvasRenderer])

type Opt = echarts.EChartsCoreOption

export const FONT = "'IBM Plex Sans', sans-serif"
export const MONO = "'IBM Plex Mono', monospace"

export function Chart({ option, height = 360, label }: { option: Opt; height?: number; label: string }) {
  const el = useRef<HTMLDivElement>(null)
  const inst = useRef<echarts.ECharts | null>(null)
  useEffect(() => {
    if (!el.current) return
    const c = echarts.init(el.current, undefined, { renderer: 'canvas' })
    inst.current = c
    const ro = new ResizeObserver(() => c.resize())
    ro.observe(el.current)
    return () => { ro.disconnect(); c.dispose(); inst.current = null }
  }, [])
  useEffect(() => { inst.current?.setOption({ animation: false, textStyle: { fontFamily: FONT }, ...option }, true) }, [option])
  return <div ref={el} role="img" aria-label={label} style={{ width: '100%', height }} />
}
