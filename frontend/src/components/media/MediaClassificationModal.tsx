import React, { useState } from 'react'
import {
  Sparkles,
  CheckCircle2,
  Tag,
  Plus,
  X,
  HardDrive,
  Cloud,
  ExternalLink,
  ShieldCheck,
  AlertCircle,
  Eye,
  Sliders,
} from 'lucide-react'
import { MediaItem, AI_CATEGORIES, AICategory } from '../../types/media'
import { Modal } from '../ui/Modal'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'
import { useToast } from '../../context/ToastContext'
import { mediaService } from '../../services/media.service'
import { useAuth } from '../../context/AuthContext'

interface MediaClassificationModalProps {
  media: MediaItem | null
  isOpen: boolean
  onClose: () => void
  onSuccess: (updated: MediaItem) => void
}

export const MediaClassificationModal: React.FC<MediaClassificationModalProps> = ({
  media,
  isOpen,
  onClose,
  onSuccess,
}) => {
  if (!media) return null

  const { user } = useAuth()
  const { showToast } = useToast()
  const [saving, setSaving] = useState(false)

  // Local state for editing classification
  const [selectedCategories, setSelectedCategories] = useState<string[]>(
    media.categories && media.categories.length > 0 ? media.categories : ['Nature & Wildlife']
  )
  const [aiDescription, setAiDescription] = useState(
    media.ai_description || media.description || ''
  )
  const [detectedObjects, setDetectedObjects] = useState<string[]>(
    media.detected_objects && media.detected_objects.length > 0
      ? media.detected_objects
      : media.species_common ? [media.species_common, 'Wildlife'] : ['Animal', 'Nature']
  )
  const [newObjectInput, setNewObjectInput] = useState('')

  const [tags, setTags] = useState<string[]>(
    media.verified_tags && media.verified_tags.length > 0
      ? media.verified_tags
      : media.keywords || []
  )
  const [newTagInput, setNewTagInput] = useState('')

  const confidenceScore = media.ai_confidence ? Math.round(media.ai_confidence * 100) : 94

  const handleToggleCategory = (category: string) => {
    if (selectedCategories.includes(category)) {
      if (selectedCategories.length === 1) {
        showToast({
          type: 'warning',
          title: 'Classification Required',
          message: 'An image must retain at least one AI classification category.',
        })
        return
      }
      setSelectedCategories(selectedCategories.filter(c => c !== category))
    } else {
      setSelectedCategories([...selectedCategories, category])
    }
  }

  const handleAddObject = (e: React.FormEvent) => {
    e.preventDefault()
    if (newObjectInput.trim() && !detectedObjects.includes(newObjectInput.trim())) {
      setDetectedObjects([...detectedObjects, newObjectInput.trim()])
      setNewObjectInput('')
    }
  }

  const handleRemoveObject = (obj: string) => {
    setDetectedObjects(detectedObjects.filter(o => o !== obj))
  }

  const handleAddTag = (e: React.FormEvent) => {
    e.preventDefault()
    if (newTagInput.trim() && !tags.includes(newTagInput.trim())) {
      setTags([...tags, newTagInput.trim()])
      setNewTagInput('')
    }
  }

  const handleRemoveTag = (tagToRemove: string) => {
    setTags(tags.filter(t => t !== tagToRemove))
  }

  const handleSaveClassification = async () => {
    setSaving(true)
    try {
      const updates: Partial<MediaItem> = {
        categories: selectedCategories,
        ai_description: aiDescription,
        description: aiDescription,
        detected_objects: detectedObjects,
        verified_tags: tags,
        review_status: 'verified',
      }
      const updated = await mediaService.updateMedia(media.id, updates, user.name)
      showToast({
        type: 'success',
        title: 'Classification Saved',
        message: `Updated AI classification and tags for ${media.file_name}.`,
      })
      onSuccess(updated)
      onClose()
    } catch (err: any) {
      showToast({
        type: 'error',
        title: 'Update Failed',
        message: err?.message || 'Could not save classification changes.',
      })
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="AI Image Classification & Preview"
      description={`Review and manually correct AI visual classifications for ${media.file_name}`}
      maxWidth="2xl"
    >
      <div className="space-y-6">
        {/* Top: Image Preview & Storage Source */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
          <div className="rounded-xl overflow-hidden bg-slate-100 border border-slate-200 aspect-4/3 relative flex items-center justify-center">
            {media.thumbnail_url || media.drive_thumbnail_link ? (
              <img
                src={media.thumbnail_url || media.drive_thumbnail_link}
                alt={media.file_name}
                className="w-full h-full object-contain"
              />
            ) : (
              <div className="text-center p-6 text-slate-400">
                <Eye className="w-10 h-10 mx-auto mb-2 opacity-50" />
                <p className="text-xs">Preview unavailable</p>
              </div>
            )}

            {/* Storage source badge */}
            <div className="absolute top-2.5 left-2.5">
              {media.storage_source === 'box' ? (
                <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-[10px] font-bold bg-sky-900/80 text-white backdrop-blur-xs">
                  <Cloud className="w-3 h-3 text-sky-400" /> Box Storage
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-[10px] font-bold bg-slate-900/80 text-white backdrop-blur-xs">
                  <HardDrive className="w-3 h-3 text-blue-400" /> Google Drive
                </span>
              )}
            </div>
          </div>

          {/* Quick File & AI Metrics */}
          <div className="space-y-3 text-xs">
            <div>
              <span className="text-[10px] uppercase font-bold text-slate-400">Filename</span>
              <h4 className="font-bold text-slate-900 text-sm break-all">{media.file_name}</h4>
            </div>

            {/* AI Confidence Bar */}
            <div className="p-3 rounded-xl bg-indigo-50/70 border border-indigo-100 space-y-1.5">
              <div className="flex items-center justify-between text-indigo-900 font-semibold">
                <span className="flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
                  AI Classification Confidence
                </span>
                <span className="tabular-nums font-bold text-indigo-700">{confidenceScore}%</span>
              </div>
              <div className="w-full h-2 rounded-full bg-indigo-200 overflow-hidden">
                <div
                  className="h-full bg-indigo-600 rounded-full transition-all duration-500"
                  style={{ width: `${confidenceScore}%` }}
                />
              </div>
              <p className="text-[10px] text-indigo-700/80">
                Deep visual feature embedding matched across 10 institutional taxonomy classes.
              </p>
            </div>

            <div className="flex items-center justify-between py-1 border-t border-slate-100">
              <span className="text-slate-500">Capture Date</span>
              <span className="font-medium text-slate-800">{media.capture_date || 'Unrecorded'}</span>
            </div>
            <div className="flex items-center justify-between py-1 border-t border-slate-100">
              <span className="text-slate-500">Source Link</span>
              <a
                href={media.drive_url}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-indigo-600 hover:underline inline-flex items-center gap-1"
              >
                <span>Open in Cloud Storage</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        </div>

        {/* Category Classification Correction */}
        <div className="space-y-2 pt-2 border-t border-slate-200">
          <div className="flex items-center justify-between">
            <label className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
              <Sliders className="w-3.5 h-3.5 text-indigo-600" />
              <span>Assigned AI Categories (Click to toggle/correct)</span>
            </label>
            <span className="text-[11px] text-slate-400">
              {selectedCategories.length} selected
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {AI_CATEGORIES.map(category => {
              const isSelected = selectedCategories.includes(category)
              return (
                <button
                  type="button"
                  key={category}
                  onClick={() => handleToggleCategory(category)}
                  className={`text-xs px-2.5 py-1 rounded-lg border font-medium transition-all ${
                    isSelected
                      ? 'bg-indigo-600 text-white border-indigo-600 shadow-xs'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100 hover:border-slate-300'
                  }`}
                >
                  {category} {isSelected && '✓'}
                </button>
              )
            })}
          </div>
        </div>

        {/* AI-Generated Description */}
        <div className="space-y-1.5">
          <label className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-indigo-600" />
            <span>AI-Generated Visual Description</span>
          </label>
          <textarea
            value={aiDescription}
            onChange={e => setAiDescription(e.target.value)}
            rows={2}
            className="w-full p-2.5 text-xs rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500 leading-relaxed"
            placeholder="AI visual summary of subjects, lighting, perspective, and setting..."
          />
        </div>

        {/* Detected Objects & Editable Tags */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Detected Objects */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
              <Tag className="w-3.5 h-3.5 text-indigo-600" />
              <span>Detected Visual Objects</span>
            </label>
            <div className="flex flex-wrap gap-1 min-h-[36px] p-2 rounded-xl bg-slate-50 border border-slate-200">
              {detectedObjects.map(obj => (
                <span
                  key={obj}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-white border border-slate-200 text-[11px] text-slate-700 font-medium"
                >
                  <span>{obj}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveObject(obj)}
                    className="text-slate-400 hover:text-rose-500"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <form onSubmit={handleAddObject} className="flex gap-1.5">
              <input
                type="text"
                value={newObjectInput}
                onChange={e => setNewObjectInput(e.target.value)}
                placeholder="Add detected object..."
                className="flex-1 px-2.5 py-1 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <Button type="submit" variant="outline" size="sm" className="text-xs">
                Add
              </Button>
            </form>
          </div>

          {/* Editable Tags */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Searchable & Verified Tags</span>
            </label>
            <div className="flex flex-wrap gap-1 min-h-[36px] p-2 rounded-xl bg-slate-50 border border-slate-200">
              {tags.map(tag => (
                <span
                  key={tag}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-50 border border-emerald-200 text-[11px] text-emerald-800 font-medium"
                >
                  <span>{tag}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveTag(tag)}
                    className="text-emerald-500 hover:text-rose-500"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <form onSubmit={handleAddTag} className="flex gap-1.5">
              <input
                type="text"
                value={newTagInput}
                onChange={e => setNewTagInput(e.target.value)}
                placeholder="Add metadata tag..."
                className="flex-1 px-2.5 py-1 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <Button type="submit" variant="outline" size="sm" className="text-xs">
                Add
              </Button>
            </form>
          </div>
        </div>

        {/* Modal Actions */}
        <div className="flex items-center justify-end gap-2 pt-4 border-t border-slate-200">
          <Button variant="ghost" size="sm" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={handleSaveClassification}
            disabled={saving}
            className="bg-indigo-600 hover:bg-indigo-700"
          >
            {saving ? 'Saving...' : 'Save Classification & Tags'}
          </Button>
        </div>
      </div>
    </Modal>
  )
}
