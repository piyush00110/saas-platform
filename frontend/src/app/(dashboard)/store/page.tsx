/** Store customization page */

'use client';

import { useState } from 'react';
import { 
  Palette, 
  Image, 
  Type, 
  Globe, 
  Shield, 
  Save,
  Eye,
} from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/Tabs';
import { cn } from '@/lib/utils';

const themeOptions = [
  { value: 'modern', label: 'Modern', description: 'Clean, minimal design with lots of whitespace' },
  { value: 'classic', label: 'Classic', description: 'Traditional e-commerce layout with sidebar' },
  { value: 'minimal', label: 'Minimal', description: 'Ultra-clean, product-focused design' },
];

const fontOptions = [
  { value: 'Inter', label: 'Inter', category: 'Sans-serif' },
  { value: 'Poppins', label: 'Poppins', category: 'Sans-serif' },
  { value: 'Montserrat', label: 'Montserrat', category: 'Sans-serif' },
  { value: 'Playfair Display', label: 'Playfair Display', category: 'Serif' },
  { value: 'Merriweather', label: 'Merriweather', category: 'Serif' },
  { value: 'Roboto', label: 'Roboto', category: 'Sans-serif' },
];

const borderRadiusOptions = [
  { value: 'none', label: 'None (Sharp)', preview: '■' },
  { value: 'sm', label: 'Small', preview: '▢' },
  { value: 'md', label: 'Medium', preview: '▢' },
  { value: 'lg', label: 'Large', preview: '⬜' },
  { value: 'full', label: 'Full (Pill)', preview: '●' },
];

const buttonStyleOptions = [
  { value: 'rounded', label: 'Rounded', preview: '( )' },
  { value: 'square', label: 'Square', preview: '[ ]' },
  { value: 'pill', label: 'Pill', preview: '(   )' },
];

const initialStoreData = {
  name: 'My Awesome Store',
  tagline: 'Discover amazing products',
  description: 'Welcome to our store! We offer the best products at great prices.',
  logo: '',
  favicon: '',
  theme: {
    layout: 'modern',
    colors: {
      primary: '#3b82f6',
      secondary: '#64748b',
      accent: '#f59e0b',
      background: '#ffffff',
      surface: '#f8fafc',
      text: '#0f172a',
      textMuted: '#64748b',
      border: '#e2e8f0',
    },
    typography: {
      heading: 'Inter',
      body: 'Inter',
    },
    borderRadius: 'md',
    buttonStyle: 'rounded',
  },
  seo: {
    metaTitle: 'My Awesome Store - Discover Amazing Products',
    metaDescription: 'Shop the latest trends at My Awesome Store. Fast shipping, easy returns, and great customer service.',
    ogTitle: 'My Awesome Store',
    ogDescription: 'Discover amazing products at great prices.',
    ogImage: '',
    twitterCard: 'summary_large_image',
  },
  domain: {
    subdomain: 'my-awesome-store',
    customDomain: '',
    sslEnabled: false,
  },
  announcement: {
    enabled: true,
    text: 'Free shipping on orders over ₹999!',
    backgroundColor: '#3b82f6',
    textColor: '#ffffff',
  },
};

export default function StorePage() {
  const [activeTab, setActiveTab] = useState('branding');
  const [storeData, setStoreData] = useState(initialStoreData);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const handleSave = async () => {
    setSaving(true);
    await new Promise(resolve => setTimeout(resolve, 1000));
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  const updateTheme = (path: string, value: any) => {
    setStoreData(prev => ({
      ...prev,
      theme: { ...prev.theme, [path]: value }
    }));
  };

  const updateColor = (colorKey: string, value: string) => {
    setStoreData(prev => ({
      ...prev,
      theme: { ...prev.theme, colors: { ...prev.theme.colors, [colorKey]: value } }
    }));
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Store Customization</h1>
          <p className="text-muted-foreground">Customize your store's appearance, branding, and settings.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setSaved(true)}>
            <Eye className="h-4 w-4 mr-2" />
            Preview
          </Button>
          <Button onClick={handleSave} disabled={saving}>
            <Save className="h-4 w-4 mr-2" />
            {saving ? 'Saving...' : 'Save Changes'}
          </Button>
        </div>
      </div>

      {saved && (
        <div className="fixed bottom-4 right-4 z-50 animate-slide-up">
          <Badge variant="success" className="px-4 py-2 text-sm">
            Changes saved successfully!
          </Badge>
        </div>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="branding">Branding</TabsTrigger>
          <TabsTrigger value="theme">Theme</TabsTrigger>
          <TabsTrigger value="layout">Layout</TabsTrigger>
          <TabsTrigger value="seo">SEO</TabsTrigger>
          <TabsTrigger value="domain">Domain</TabsTrigger>
        </TabsList>

        {/* Branding Tab */}
        <TabsContent value="branding" className="space-y-6">
          <Card>
            <div className="p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Image className="h-5 w-5" /> Store Identity
              </h3>
              <div className="grid gap-4 md:grid-cols-2">
                <Input
                  label="Store Name"
                  value={storeData.name}
                  onChange={e => setStoreData({ ...storeData, name: e.target.value })}
                  placeholder="Enter your store name"
                />
                <Input
                  label="Tagline"
                  value={storeData.tagline}
                  onChange={e => setStoreData({ ...storeData, tagline: e.target.value })}
                  placeholder="Short catchy phrase"
                />
                <Textarea
                  label="Description"
                  value={storeData.description}
                  onChange={e => setStoreData({ ...storeData, description: e.target.value })}
                  placeholder="Tell customers about your store"
                  rows={3}
                />
              </div>
            </Card>

            <Card>
              <div className="p-6">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <Palette className="h-5 w-5" /> Logo & Favicon
                </h3>
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium mb-2">Store Logo</label>
                    <div className="border-2 border-dashed border-border rounded-lg p-8 text-center">
                      {storeData.logo ? (
                        <img src={storeData.logo} alt="Logo" className="max-h-20 mx-auto" />
                      ) : (
                        <div className="text-muted-foreground">
                          <Image className="h-12 w-12 mx-auto mb-4 text-muted-foreground/50" />
                          <p>No logo uploaded</p>
                          <Button variant="outline" className="mt-2" onClick={() => {}}>
                            Upload Logo
                          </Button>
                        </div>
                      )}
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium mb-2">Favicon</label>
                    <div className="border-2 border-dashed border-border rounded-lg p-8 text-center">
                      {storeData.favicon ? (
                        <img src={storeData.favicon} alt="Favicon" className="w-16 h-16 mx-auto" />
                      ) : (
                        <div className="text-muted-foreground">
                          <Image className="h-12 w-12 mx-auto mb-4 text-muted-foreground/50" />
                          <p>No favicon uploaded</p>
                          <Button variant="outline" className="mt-2" onClick={() => {}}>
                            Upload Favicon
                          </Button>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </Card>

              <Card>
                <div className="p-6">
                  <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <Megaphone className="h-5 w-5" /> Announcement Bar
                  </h3>
                  <div className="space-y-4">
                    <label className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={storeData.announcement.enabled}
                        onChange={e => setStoreData({ ...storeData, announcement: { ...storeData.announcement, enabled: e.target.checked } })}
                        className="h-4 w-4 rounded border-input"
                      />
                      <span>Enable announcement bar</span>
                    </label>
                    {storeData.announcement.enabled && (
                      <div className="grid gap-4 md:grid-cols-3">
                        <Input
                          label="Announcement Text"
                          value={storeData.announcement.text}
                          onChange={e => setStoreData({ ...storeData, announcement: { ...storeData.announcement, text: e.target.value } })}
                        />
                        <Input
                          label="Background Color"
                          type="color"
                          value={storeData.announcement.backgroundColor}
                          onChange={e => setStoreData({ ...storeData, announcement: { ...storeData.announcement, backgroundColor: e.target.value } })}
                        />
                        <Input
                          label="Text Color"
                          type="color"
                          value={storeData.announcement.textColor}
                          onChange={e => setStoreData({ ...storeData, announcement: { ...storeData.announcement, textColor: e.target.value } })}
                        />
                      </div>
                    )}
                  </div>
                </Card>
              )}
            </TabsContent>

            {/* Theme Tab */}
            <TabsContent value="theme" className="space-y-6">
              <Card>
                <div className="p-6">
                  <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                    <Palette className="h-5 w-5" /> Color Scheme
                  </h3>
                  <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-6">
                    {Object.entries(storeData.theme.colors).map(([key, value]) => (
                      <div key={key} className="space-y-2">
                        <label className="block text-sm font-medium capitalize">{key}</label>
                        <div className="flex items-center gap-3">
                          <input
                            type="color"
                            value={value}
                            onChange={e => updateColor(key, e.target.value)}
                            className="h-10 w-12 rounded-lg border border-input cursor-pointer"
                          />
                          <Input
                            value={value}
                            onChange={e => updateColor(key, e.target.value)}
                            placeholder="#000000"
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>

                <Card>
                  <div className="p-6">
                    <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                      <Type className="h-5 w-5" /> Typography
                    </h3>
                    <div className="grid gap-4 md:grid-cols-2">
                      <Select
                        label="Heading Font"
                        value={storeData.theme.typography.heading}
                        onChange={e => updateTheme('typography', { ...storeData.theme.typography, heading: e.target.value })}
                        options={fontOptions.map(f => ({ value: f.value, label: `${f.label} (${f.category})` }))}
                      />
                      <Select
                        label="Body Font"
                        value={storeData.theme.typography.body}
                        onChange={e => updateTheme('typography', { ...storeData.theme.typography, body: e.target.value })}
                        options={fontOptions.map(f => ({ value: f.value, label: `${f.label} (${f.category})` }))}
                      />
                    </div>
                  </Card>

                  <Card>
                    <div className="p-6">
                      <h3 className="text-lg font-semibold mb-4">Border Radius & Button Style</h3>
                      <div className="grid gap-4 md:grid-cols-2">
                        <Select
                          label="Border Radius"
                          value={storeData.theme.borderRadius}
                          onChange={e => updateTheme('borderRadius', e.target.value)}
                          options={borderRadiusOptions.map(o => ({ value: o.value, label: `${o.preview} ${o.label}` }))}
                        />
                        <Select
                          label="Button Style"
                          value={storeData.theme.buttonStyle}
                          onChange={e => updateTheme('buttonStyle', e.target.value)}
                          options={buttonStyleOptions.map(o => ({ value: o.value, label: `${o.preview} ${o.label}` }))}
                        />
                      </div>
                    </Card>
                  </TabsContent>

                  {/* Layout Tab */}
                  <TabsContent value="layout" className="space-y-6">
                    <Card>
                      <div className="p-6">
                        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                          <Layout className="h-5 w-5" /> Page Layout
                        </h3>
                        <div className="grid gap-4 md:grid-cols-3">
                          {themeOptions.map(theme => (
                            <label
                              key={theme.value}
                              className={cn(
                                'relative cursor-pointer',
                                'border-2 rounded-xl p-4 transition-all',
                                storeData.theme.layout === theme.value
                                  ? 'border-primary bg-primary/5'
                                  : 'border-border hover:border-primary/50'
                              )}
                            >
                              <input
                                type="radio"
                                name="layout"
                                value={theme.value}
                                checked={storeData.theme.layout === theme.value}
                                onChange={e => updateTheme('layout', e.target.value)}
                                className="sr-only"
                              />
                              <div className="text-center">
                                <div className="w-24 h-16 mx-auto mb-3 rounded-lg bg-muted/50 flex items-center justify-center">
                                  <Palette className="h-8 w-8 text-muted-foreground/50" />
                                </div>
                                <p className="font-medium">{theme.label}</p>
                                <p className="text-sm text-muted-foreground mt-1">{theme.description}</p>
                              </div>
                            </label>
                          ))}
                        </div>
                      </Card>
                    </TabsContent>

                    {/* SEO Tab */}
                    <TabsContent value="seo" className="space-y-6">
                      <Card>
                        <div className="p-6">
                          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                            <Search className="h-5 w-5" /> Search Engine Optimization
                          </h3>
                          <div className="space-y-4">
                            <Input
                              label="Meta Title"
                              value={storeData.seo.metaTitle}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, metaTitle: e.target.value } })}
                              placeholder="Enter meta title (50-60 chars)"
                              maxLength={60}
                            />
                            <Textarea
                              label="Meta Description"
                              value={storeData.seo.metaDescription}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, metaDescription: e.target.value } })}
                              placeholder="Enter meta description (150-160 chars)"
                              maxLength={160}
                              rows={3}
                            />
                            <Input
                              label="OG Title"
                              value={storeData.seo.ogTitle}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, ogTitle: e.target.value } })}
                            />
                            <Textarea
                              label="OG Description"
                              value={storeData.seo.ogDescription}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, ogDescription: e.target.value } })}
                              rows={2}
                            />
                            <Input
                              label="OG Image URL"
                              value={storeData.seo.ogImage}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, ogImage: e.target.value } })}
                              placeholder="https://example.com/og-image.jpg"
                            />
                            <Select
                              label="Twitter Card"
                              value={storeData.seo.twitterCard}
                              onChange={e => setStoreData({ ...storeData, seo: { ...storeData.seo, twitterCard: e.target.value } })}
                              options={[
                                { value: 'summary', label: 'Summary' },
                                { value: 'summary_large_image', label: 'Summary Large Image' },
                              ]}
                            />
                          </div>
                        </Card>
                      </TabsContent>

                      {/* Domain Tab */}
                      <TabsContent value="domain" className="space-y-6">
                        <Card>
                          <div className="p-6">
                            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                              <Globe className="h-5 w-5" /> Domain Settings
                            </h3>
                            <div className="space-y-4">
                              <div>
                                <label className="block text-sm font-medium mb-2">Subdomain</label>
                                <div className="flex items-center gap-2">
                                  <Input
                                    value={storeData.domain.subdomain}
                                    onChange={e => setStoreData({ ...storeData, domain: { ...storeData.domain, subdomain: e.target.value } })}
                                    placeholder="your-store"
                                    className="flex-1"
                                  />
                                  <span className="text-muted-foreground px-3 py-2 bg-muted rounded-lg">.shopflow.io</span>
                                </div>
                                <p className="text-sm text-muted-foreground mt-1">Your free subdomain. Changes take effect immediately.</p>
                              </div>

                              <div>
                                <label className="block text-sm font-medium mb-2">Custom Domain</label>
                                <div className="flex items-center gap-2">
                                  <Input
                                    value={storeData.domain.customDomain}
                                    onChange={e => setStoreData({ ...storeData, domain: { ...storeData.domain, customDomain: e.target.value } })}
                                    placeholder="yourbrand.com"
                                    className="flex-1"
                                  />
                                  <Button variant="outline" onClick={() => {}}>
                                    Verify DNS
                                  </Button>
                                </div>
                                <p className="text-sm text-muted-foreground mt-1">
                                  Add your own domain (e.g., yourbrand.com). Requires DNS configuration.
                                </p>
                              </div>

                              <div className="flex items-center gap-3 p-4 bg-muted/50 rounded-lg">
                                <Shield className="h-5 w-5 text-muted-foreground" />
                                <div>
                                  <label className="flex items-center gap-2 cursor-pointer">
                                    <input
                                      type="checkbox"
                                      checked={storeData.domain.sslEnabled}
                                      onChange={e => setStoreData({ ...storeData, domain: { ...storeData.domain, sslEnabled: e.target.checked } })}
                                      className="h-4 w-4 rounded border-input"
                                    />
                                    <span className="font-medium">Force HTTPS (SSL)</span>
                                  </label>
                                  <p className="text-sm text-muted-foreground ml-7">Automatically redirect HTTP to HTTPS</p>
                                </div>
                              </div>
                            </div>
                          </Card>
                        </TabsContent>
                      </Tabs>
                    </div>
                  );
                }