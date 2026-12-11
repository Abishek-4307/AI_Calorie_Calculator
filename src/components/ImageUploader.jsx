import React, { useEffect, useRef, useState } from 'react'
import { AlertCircle, Camera, ImagePlus, Loader2, RefreshCw, Sparkles, Trash2, Upload, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { toast } from 'sonner'

const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp']
const ALLOWED_IMAGE_EXT_RE = /\.(jpe?g|png|webp)$/i

function mapCameraError(err) {
  const name = err?.name || ''
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
    return 'Camera permission was denied. Please allow camera access in your browser settings or upload an image.'
  }
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
    return 'No camera device was detected on this device. Please upload an image instead.'
  }
  if (name === 'NotReadableError' || name === 'TrackStartError') {
    return 'Your camera is currently in use by another application. Close other camera apps or upload an image.'
  }
  if (name === 'SecurityError') {
    return 'Camera access requires a secure HTTPS or localhost connection.'
  }
  return 'Unable to access camera. Please allow permission or upload an image.'
}

export function ImageUploader({
  imagePreview,
  onImageSelect,
  onRemoveImage,
  onAnalyze,
  isAnalyzing = false,
  uploadProgress = 0,
  analyzeDisabled = false,
}) {
  const fileInputRef = useRef(null)
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const [isDragging, setIsDragging] = useState(false)
  const [cameraOpen, setCameraOpen] = useState(false)
  const [capturedFromCamera, setCapturedFromCamera] = useState(false)
  const [uploaderError, setUploaderError] = useState('')

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop())
      streamRef.current = null
    }
    setCameraOpen(false)
  }

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
      }
    }
  }, [])

  const processFile = (file) => {
    if (!file) return
    setUploaderError('')

    if (file.size === 0) {
      const msg = 'The selected file is empty (0 bytes). Please choose a valid meal image.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }

    const typeOk =
      ALLOWED_IMAGE_TYPES.includes((file.type || '').toLowerCase()) ||
      ALLOWED_IMAGE_EXT_RE.test(file.name || '')
    if (!typeOk) {
      const msg = 'Unsupported file format. Please upload a JPG, JPEG, PNG, or WEBP image.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      const msg = 'Image exceeds the 5 MB limit. Please select a smaller file.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }

    const reader = new FileReader()
    reader.onerror = () => {
      const msg = 'Failed to read the selected image file. Please try another file.'
      setUploaderError(msg)
      toast.error(msg)
    }
    reader.onload = () => {
      setCapturedFromCamera(false)
      onImageSelect(reader.result, file)
    }
    reader.readAsDataURL(file)
  }

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    processFile(file)
    e.target.value = ''
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    if (isAnalyzing) return
    const file = e.dataTransfer.files?.[0]
    processFile(file)
  }

  const handleOpenCamera = async () => {
    if (isAnalyzing) return
    setUploaderError('')
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      const msg = 'Camera access is not supported in this browser. Please upload an image instead.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      })
      streamRef.current = stream
      setCameraOpen(true)
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream
        }
      }, 60)
    } catch (err) {
      const msg = mapCameraError(err)
      setUploaderError(msg)
      toast.error(msg)
    }
  }

  const handleCapturePhoto = () => {
    const video = videoRef.current
    if (!video || !video.videoWidth || !video.videoHeight) {
      const msg = 'Camera feed is still initializing. Please wait a moment and try again.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d')
    if (!ctx) {
      const msg = 'Unable to capture photo from camera feed.'
      setUploaderError(msg)
      toast.error(msg)
      return
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    const dataUrl = canvas.toDataURL('image/png')
    canvas.toBlob((blob) => {
      if (!blob || blob.size === 0) {
        const msg = 'Captured photo was empty. Please retake the photo.'
        setUploaderError(msg)
        toast.error(msg)
        return
      }
      if (blob.size > MAX_FILE_SIZE_BYTES) {
        const msg = 'Captured image exceeds the 5 MB limit. Try moving slightly back or upload a compressed file.'
        setUploaderError(msg)
        toast.error(msg)
        return
      }
      const capturedFile = new File([blob], `camera-capture-${Date.now()}.png`, { type: 'image/png' })
      stopCamera()
      setUploaderError('')
      setCapturedFromCamera(true)
      onImageSelect(dataUrl, capturedFile)
    }, 'image/png')
  }

  const handleRemove = () => {
    setUploaderError('')
    setCapturedFromCamera(false)
    onRemoveImage()
  }

  return (
    <div className="space-y-4">
      {cameraOpen ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950">
          <div className="relative aspect-video w-full">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="h-full w-full object-cover"
            />
          </div>
          <div className="flex items-center justify-between bg-white p-4">
            <p className="text-xs text-slate-500">Position your meal clearly in the frame.</p>
            <div className="flex items-center gap-2">
              <Button type="button" variant="outline" size="sm" onClick={stopCamera}>
                <X className="h-4 w-4" />
                Cancel
              </Button>
              <Button type="button" size="sm" onClick={handleCapturePhoto}>
                <Camera className="h-4 w-4" />
                Capture Photo
              </Button>
            </div>
          </div>
        </div>
      ) : imagePreview ? (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-50">
          <div className="relative aspect-video max-h-80 w-full overflow-hidden bg-slate-100">
            <img
              src={imagePreview}
              alt="Uploaded meal preview"
              className="h-full w-full object-contain"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-white p-4">
            <Button
              type="button"
              variant="outline"
              onClick={handleRemove}
              disabled={isAnalyzing}
              className="text-red-600 hover:bg-red-50 hover:text-red-700"
            >
              <Trash2 className="h-4 w-4" />
              Remove Image
            </Button>
            <div className="flex flex-wrap items-center gap-2">
              {capturedFromCamera ? (
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleOpenCamera}
                  disabled={isAnalyzing}
                >
                  <RefreshCw className="h-4 w-4" />
                  Retake Photo
                </Button>
              ) : null}
              <Button
                type="button"
                variant="outline"
                onClick={() => fileInputRef.current?.click()}
                disabled={isAnalyzing}
              >
                <Upload className="h-4 w-4" />
                Replace
              </Button>
              <Button
                type="button"
                onClick={onAnalyze}
                disabled={isAnalyzing || analyzeDisabled}
              >
                {isAnalyzing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                {isAnalyzing
                  ? uploadProgress > 0 && uploadProgress < 100
                    ? `Uploading (${uploadProgress}%)...`
                    : 'Analyzing Food...'
                  : 'Analyze Food'}
              </Button>
            </div>
          </div>
          {isAnalyzing ? (
            <div className="border-t border-slate-100 bg-slate-50 px-4 py-2.5">
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all duration-200"
                  style={{ width: `${Math.max(uploadProgress, 12)}%` }}
                />
              </div>
              <p className="mt-1 text-center text-xs text-slate-500">
                {uploadProgress < 100
                  ? `Uploading image (${uploadProgress}%)...`
                  : 'Running MobileNetV2 food classification...'}
              </p>
            </div>
          ) : null}
        </div>
      ) : (
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={cn(
            'flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors',
            isDragging
              ? 'border-emerald-500 bg-emerald-50/70'
              : 'border-slate-200 bg-slate-50/60 hover:border-emerald-300 hover:bg-slate-50'
          )}
        >
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
            <ImagePlus className="h-7 w-7" />
          </div>
          <h3 className="font-display text-base font-semibold text-slate-900">
            Drag & drop your meal photo here
          </h3>
          <p className="mt-1 max-w-sm text-sm text-slate-500">
            Supports JPG, JPEG, PNG, or WEBP images (max 5 MB). Or use your device camera to capture your plate.
          </p>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Button type="button" onClick={() => fileInputRef.current?.click()}>
              <Upload className="h-4 w-4" />
              Upload Image
            </Button>
            <Button type="button" variant="outline" onClick={handleOpenCamera}>
              <Camera className="h-4 w-4" />
              Open Camera
            </Button>
          </div>
        </div>
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        onChange={handleFileChange}
        className="hidden"
      />

      {uploaderError ? (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
          <p className="leading-relaxed">{uploaderError}</p>
        </div>
      ) : null}
    </div>
  )
}
