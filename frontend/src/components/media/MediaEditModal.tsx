import React, { useState } from 'react'
import { MediaItem, UsageRightsStatus } from '../../types/media'
import { Modal } from '../ui/Modal'
import { Input } from '../ui/Input'
import { Select } from '../ui/Select'
import { Button } from '../ui/Button'
import { useToast } from '../../context/ToastContext'
import { mediaService } from '../../services/media.service'
import { useAuth } from '../../context/AuthContext'

interface MediaEditModalProps {
  media: MediaItem
  isOpen: boolean
  onClose: () => void
  onSuccess: (updated: MediaItem) => void
}

export const MediaEditModal: React.FC<MediaEditModalProps> = ({
  media,
  isOpen,
  onClose,
  onSuccess,
}) => {
  const { user } = useAuth()
  const { showToast } = useToast()
  const [loading, setLoading] = useState(false)

  const [formData, setFormData] = useState({
    species_common: media.species_common || '',
    species_scientific: media.species_scientific || '',
    location: media.location || '',
    capture_date: media.capture_date || '',
    photographer: media.photographer || '',
    programme: media.programme || '',
    description: media.description || '',
    usage_rights_status: media.usage_rights_status as UsageRightsStatus,
    usage_license: media.usage_license || '',
    credit_requirements: media.credit_requirements || '',
    consent_status: media.consent_status || '',
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const updated = await mediaService.updateMedia(media.id, formData, user.name)
      showToast({
        type: 'success',
        title: 'Metadata Updated',
        message: `Successfully saved metadata for ${media.file_name}`,
      })
      onSuccess(updated)
      onClose()
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Save Failed',
        message: err instanceof Error ? err.message : 'Failed to update metadata',
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Edit Media Metadata"
      description={`Update indexed descriptive metadata for ${media.file_name}. Note: Original Drive file is not modified.`}
      maxWidth="xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input
            label="Common Species Name"
            value={formData.species_common}
            onChange={e => setFormData({ ...formData, species_common: e.target.value })}
            placeholder="e.g. Asian Elephant"
          />
          <Input
            label="Scientific Name"
            value={formData.species_scientific}
            onChange={e => setFormData({ ...formData, species_scientific: e.target.value })}
            placeholder="e.g. Elephas maximus"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input
            label="Location"
            value={formData.location}
            onChange={e => setFormData({ ...formData, location: e.target.value })}
            placeholder="e.g. Bandipur Tiger Reserve, Karnataka"
          />
          <Input
            type="date"
            label="Capture Date"
            value={formData.capture_date}
            onChange={e => setFormData({ ...formData, capture_date: e.target.value })}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input
            label="Photographer / Contributor"
            value={formData.photographer}
            onChange={e => setFormData({ ...formData, photographer: e.target.value })}
            placeholder="e.g. Dr. K. Ranganathan"
          />
          <Input
            label="Associated Programme / Study"
            value={formData.programme}
            onChange={e => setFormData({ ...formData, programme: e.target.value })}
            placeholder="e.g. Wild Surakshe Corridor Monitoring"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-cws-text-primary tracking-wide mb-1.5">
            Description
          </label>
          <textarea
            rows={3}
            value={formData.description}
            onChange={e => setFormData({ ...formData, description: e.target.value })}
            className="w-full rounded-lg border border-cws-border px-3 py-2 text-sm text-cws-text-primary focus:outline-none focus:ring-2 focus:ring-cws-navy-500 shadow-subtle"
            placeholder="Detailed description of visible wildlife, behaviour, or field context..."
          />
        </div>

        <div className="pt-2 border-t border-cws-borderSubtle space-y-3">
          <h4 className="text-xs font-bold text-cws-navy uppercase tracking-wider">
            Usage Rights & Permissions
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Select
              label="Usage Rights Status"
              value={formData.usage_rights_status}
              onChange={e => setFormData({ ...formData, usage_rights_status: e.target.value as UsageRightsStatus })}
              options={[
                { value: 'known', label: 'Known Rights' },
                { value: 'unknown', label: 'Unknown / Unverified' },
                { value: 'restricted', label: 'Restricted (Internal Only)' },
              ]}
            />
            <Input
              label="License Reference"
              value={formData.usage_license}
              onChange={e => setFormData({ ...formData, usage_license: e.target.value })}
              placeholder="e.g. CC-BY-NC 4.0 CWS Archive"
            />
          </div>

          <Input
            label="Attribution / Credit Requirements"
            value={formData.credit_requirements}
            onChange={e => setFormData({ ...formData, credit_requirements: e.target.value })}
            placeholder="e.g. Credit: Centre for Wildlife Studies / Dr. K. Ranganathan"
          />
        </div>

        <div className="flex items-center justify-end gap-2 pt-3 border-t border-cws-borderSubtle">
          <Button variant="outline" onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" isLoading={loading}>
            Save Changes
          </Button>
        </div>
      </form>
    </Modal>
  )
}
