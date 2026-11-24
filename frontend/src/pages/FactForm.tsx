import React, { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { factsService } from '../services/facts.service'
import { FactCategory } from '../types/facts'
import { Input } from '../components/ui/Input'
import { Select } from '../components/ui/Select'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { ChevronLeft } from 'lucide-react'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export const FactForm: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const isEditing = Boolean(id)
  const navigate = useNavigate()
  const { user } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [formData, setFormData] = useState({
    title: '',
    fact_value: '',
    description: '',
    category: 'Programme' as FactCategory,
    reporting_period: '',
    source_document_name: '',
    source_drive_file_id: '',
    source_url: '',
  })

  const [errors, setErrors] = useState<Record<string, string>>({})

  const { data: existingFact, isLoading } = useQuery({
    queryKey: ['factItem', id],
    queryFn: () => factsService.getFactById(id!),
    enabled: isEditing,
  })

  useEffect(() => {
    if (existingFact) {
      setFormData({
        title: existingFact.title,
        fact_value: existingFact.fact_value,
        description: existingFact.description,
        category: existingFact.category,
        reporting_period: existingFact.reporting_period,
        source_document_name: existingFact.source_document_name,
        source_drive_file_id: existingFact.source_drive_file_id || '',
        source_url: existingFact.source_url || '',
      })
    }
  }, [existingFact])

  const validate = () => {
    const newErrors: Record<string, string> = {}
    if (!formData.title.trim()) newErrors.title = 'Fact title is required'
    if (!formData.fact_value.trim()) newErrors.fact_value = 'Fact value / statement is required'
    if (!formData.reporting_period.trim()) newErrors.reporting_period = 'Reporting period is required'
    if (!formData.source_document_name.trim()) newErrors.source_document_name = 'Source document reference is required'
    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (isEditing) {
        return factsService.updateFact(id!, formData, user.name)
      } else {
        return factsService.createFact(formData, user.name)
      }
    },
    onSuccess: savedFact => {
      queryClient.invalidateQueries({ queryKey: ['facts'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
      if (isEditing) {
        queryClient.invalidateQueries({ queryKey: ['factItem', id] })
      }
      showToast({
        type: 'success',
        title: isEditing ? 'Fact Updated' : 'Fact Created',
        message: 'Saved successfully. Status is set to Pending Review.',
      })
      navigate(`/facts/${savedFact.id}`)
    },
    onError: err => {
      showToast({
        type: 'error',
        title: 'Save Failed',
        message: err instanceof Error ? err.message : 'Unable to save fact record',
      })
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!validate()) return
    saveMutation.mutate()
  }

  if (isEditing && isLoading) {
    return <div className="p-8 text-center text-sm text-slate-400">Loading fact details...</div>
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <Link
          to="/facts"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-cws-navy hover:text-cws-green"
        >
          <ChevronLeft className="w-4 h-4" />
          <span>Back to Approved Facts</span>
        </Link>
      </div>

      <div className="bg-white rounded-2xl border border-cws-border p-6 sm:p-8 shadow-card space-y-6">
        <div>
          <h1 className="text-xl font-bold text-cws-navy tracking-tight">
            {isEditing ? 'Edit Institutional Fact' : 'Add Institutional Fact or Statistic'}
          </h1>
          <p className="text-xs text-cws-text-secondary mt-1">
            Institutional records must link to a verified source document and specify an exact reporting period.
          </p>
        </div>

        <Alert variant="info" title="Strict Approval Workflow">
          All new facts and edits automatically enter <strong>Pending Review</strong> status. A fact
          never becomes approved until verified by an authorised scientific or administrative reviewer.
        </Alert>

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Fact Title *"
            value={formData.title}
            onChange={e => setFormData({ ...formData, title: e.target.value })}
            placeholder="e.g. Wild Surakshe Community Outreach Reach"
            errorText={errors.title}
          />

          <div>
            <label className="block text-xs font-semibold text-cws-text-primary tracking-wide mb-1.5">
              Fact Value / Information Statement *
            </label>
            <textarea
              rows={3}
              value={formData.fact_value}
              onChange={e => setFormData({ ...formData, fact_value: e.target.value })}
              placeholder="e.g. 520,000+ individuals reached across 4,800+ villages bordering wildlife sanctuaries."
              className="w-full rounded-lg border border-cws-border px-3 py-2 text-sm text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500 shadow-subtle"
            />
            {errors.fact_value && (
              <p className="text-xs text-rose-600 font-medium mt-1">{errors.fact_value}</p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Select
              label="Category"
              value={formData.category}
              onChange={e => setFormData({ ...formData, category: e.target.value as FactCategory })}
              options={[
                { value: 'Programme', label: 'Programme' },
                { value: 'Statistics', label: 'Statistics' },
                { value: 'Conservation', label: 'Conservation' },
                { value: 'Organisation', label: 'Organisation' },
              ]}
            />

            <Input
              label="Reporting Period *"
              value={formData.reporting_period}
              onChange={e => setFormData({ ...formData, reporting_period: e.target.value })}
              placeholder="e.g. April 2020 – December 2023"
              errorText={errors.reporting_period}
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-cws-text-primary tracking-wide mb-1.5">
              Contextual Description
            </label>
            <textarea
              rows={2}
              value={formData.description}
              onChange={e => setFormData({ ...formData, description: e.target.value })}
              placeholder="Additional methodological details or audit context..."
              className="w-full rounded-lg border border-cws-border px-3 py-2 text-sm text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500 shadow-subtle"
            />
          </div>

          <div className="pt-2 border-t border-cws-borderSubtle space-y-3">
            <h4 className="text-xs font-bold text-cws-navy uppercase tracking-wider">
              Source Traceability
            </h4>

            <Input
              label="Source Document Name *"
              value={formData.source_document_name}
              onChange={e => setFormData({ ...formData, source_document_name: e.target.value })}
              placeholder="e.g. Wild Surakshe Comprehensive Phase-1 Evaluation Report"
              errorText={errors.source_document_name}
            />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Source Drive File ID"
                value={formData.source_drive_file_id}
                onChange={e => setFormData({ ...formData, source_drive_file_id: e.target.value })}
                placeholder="e.g. 1L8yX7W_wild_surakshe_phase1_eval"
              />

              <Input
                label="Direct Source URL (Google Drive link)"
                value={formData.source_url}
                onChange={e => setFormData({ ...formData, source_url: e.target.value })}
                placeholder="https://drive.google.com/file/d/..."
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-cws-borderSubtle">
            <Button variant="outline" onClick={() => navigate('/facts')} disabled={saveMutation.isPending}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" isLoading={saveMutation.isPending}>
              {isEditing ? 'Save Changes' : 'Submit Fact for Review'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
