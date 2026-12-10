import React, { useState } from 'react'
import { MediaItem, UsageRightsStatus } from '../../types/media'
import { Modal } from '../ui/Modal'
import { Input } from '../ui/Input'
import { Select } from '../ui/Select'
import { Button } from '../ui/Button'
import { useToast } from '../../context/ToastContext'
import { useAuth } from '../../context/AuthContext'
import { mediaService } from '../../services/media.service'
import { normalizeRightsStatus } from '../../utils/rights'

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
  const { showToast } = useToast()
  const { permissions, user } = useAuth()
  const [loading, setLoading] = useState(false)

  const canVerifyRights = Boolean(
    permissions.canVerifyRights || user?.role === 'admin' || user?.role === 'reviewer'
  )
  const currentRights = normalizeRightsStatus(media.usage_rights_status)
  const rightsLockedForNonReviewer =
    !canVerifyRights && (currentRights === 'restricted' || currentRights === 'cleared')

  const [formData, setFormData] = useState({
    species_common: media.species_common || '',
    species_scientific: media.species_scientific || '',
    location: media.location || '',
    capture_date: media.capture_date || '',
    photographer: media.photographer || '',
    programme: media.programme || '',
    description: media.description || '',
    usage_rights_status: currentRights as UsageRightsStatus,
    copyright_holder: media.copyright_holder || '',
    usage_license: media.usage_license || '',
    usage_restrictions: media.usage_restrictions || '',
    credit_requirements: media.credit_requirements || '',
    consent_status: media.consent_status || '',
    rights_source: media.rights_source || '',
    rights_notes: media.rights_notes || '',
    rights_change_reason: '',
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const payload = rightsLockedForNonReviewer
        ? {
            species_common: formData.species_common,
            species_scientific: formData.species_scientific,
            location: formData.location,
            capture_date: formData.capture_date,
            photographer: formData.photographer,
            programme: formData.programme,
            description: formData.description,
          }
        : formData
      const updated = await mediaService.updateMedia(media.id, payload)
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

          {rightsLockedForNonReviewer ? (
            <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
              Protected usage rights on <strong className="capitalize">{currentRights}</strong> media can only be modified or verified by an authorized Reviewer or Admin. Descriptive metadata above can still be updated.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Select
                  label="Usage Rights Status"
                  value={formData.usage_rights_status}
                  onChange={e =>
                    setFormData({ ...formData, usage_rights_status: e.target.value as UsageRightsStatus })
                  }
                  options={
                    canVerifyRights
                      ? [
                          { value: 'unknown', label: 'Unknown (External Blocked)' },
                          { value: 'pending_verification', label: 'Pending Verification (External Blocked)' },
                          { value: 'unclear', label: 'Unclear / Conflicting (External Blocked)' },
                          { value: 'restricted', label: 'Restricted (Internal Only)' },
                          { value: 'cleared', label: 'Cleared (Verified for Review)' },
                        ]
                      : [
                          { value: 'unknown', label: 'Unknown (External Blocked)' },
                          { value: 'pending_verification', label: 'Pending Verification (Submit for Review)' },
                          { value: 'unclear', label: 'Unclear / Conflicting (External Blocked)' },
                          { value: 'restricted', label: 'Restricted (Internal Only)' },
                        ]
                  }
                />
                <Input
                  label="Copyright Holder"
                  value={formData.copyright_holder}
                  onChange={e => setFormData({ ...formData, copyright_holder: e.target.value })}
                  placeholder="e.g. Centre for Wildlife Studies (CWS)"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  label="License Type / Reference"
                  value={formData.usage_license}
                  onChange={e => setFormData({ ...formData, usage_license: e.target.value })}
                  placeholder="e.g. CC-BY-NC 4.0 CWS Archive"
                />
                <Input
                  label="Source of Rights Information"
                  value={formData.rights_source}
                  onChange={e => setFormData({ ...formData, rights_source: e.target.value })}
                  placeholder="e.g. Signed donor release form #2025-14"
                />
              </div>

              <Input
                label="Attribution / Credit Requirements"
                value={formData.credit_requirements}
                onChange={e => setFormData({ ...formData, credit_requirements: e.target.value })}
                placeholder="e.g. Credit: Centre for Wildlife Studies / Dr. K. Ranganathan"
              />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  label="Usage Restrictions"
                  value={formData.usage_restrictions}
                  onChange={e => setFormData({ ...formData, usage_restrictions: e.target.value })}
                  placeholder="e.g. No commercial distribution; no GPS disclosure"
                />
                <Input
                  label="Consent Status"
                  value={formData.consent_status}
                  onChange={e => setFormData({ ...formData, consent_status: e.target.value })}
                  placeholder="e.g. Research outreach only"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  label="Rights Notes"
                  value={formData.rights_notes}
                  onChange={e => setFormData({ ...formData, rights_notes: e.target.value })}
                  placeholder="Context or verification notes"
                />
                <Input
                  label="Audit Reason for Rights Change"
                  value={formData.rights_change_reason}
                  onChange={e => setFormData({ ...formData, rights_change_reason: e.target.value })}
                  placeholder="Optional reason logged in audit trail"
                />
              </div>
            </>
          )}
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
