import { useQuery } from '@tanstack/react-query'
import { api } from './api'

export const useModel = () => useQuery({ queryKey: ['model'], queryFn: api.model, staleTime: Infinity })
export const useReference = () => useQuery({ queryKey: ['reference'], queryFn: api.reference, staleTime: Infinity })
export const useDemos = () => useQuery({ queryKey: ['demos'], queryFn: api.demos, staleTime: Infinity })
