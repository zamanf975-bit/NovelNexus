-- ====================================================================
-- NovelNexus Catalog Expansion Seed — Supabase SQL
-- Read-only preparation: do not execute without explicit approval.
-- Idempotent: safe to re-run (every INSERT uses ON CONFLICT DO NOTHING).
-- Does not overwrite existing rows.
-- Target: 49 existing + 76 new books (125 total).
-- ====================================================================

BEGIN;

-- ====================================================================
-- 1. Insert genres (reuse existing)
-- ====================================================================

INSERT INTO public.genres (name, slug) VALUES ('Adventure', 'adventure') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Anti-War', 'anti-war') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Children''s', 'children-s') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Classic', 'classic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Comedy', 'comedy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Coming of Age', 'coming-of-age') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Cyberpunk', 'cyberpunk') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Dark Fantasy', 'dark-fantasy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Detective Fiction', 'detective-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Dystopia', 'dystopia') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Epic Fantasy', 'epic-fantasy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Fantasy', 'fantasy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Gothic', 'gothic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Hard Science Fiction', 'hard-science-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Historical Fiction', 'historical-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Horror', 'horror') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Literary Fiction', 'literary-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Magical Realism', 'magical-realism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Military', 'military') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Military Fiction', 'military-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Mystery', 'mystery') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Mythology', 'mythology') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Non-Fiction', 'non-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Philosophical Fiction', 'philosophical-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Philosophy', 'philosophy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Poetry', 'poetry') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Post-Apocalyptic', 'post-apocalyptic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Psychological Fiction', 'psychological-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Romance', 'romance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Satire', 'satire') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Science Fiction', 'science-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Thriller', 'thriller') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.genres (name, slug) VALUES ('Young Adult', 'young-adult') ON CONFLICT (slug) DO NOTHING;

-- ====================================================================
-- 2. Insert themes (reuse existing)
-- ====================================================================

INSERT INTO public.themes (name, slug) VALUES ('Absurdity', 'absurdity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Acceptance', 'acceptance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Addiction', 'addiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Adolescence', 'adolescence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Adventure', 'adventure') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Alienation', 'alienation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Ambition', 'ambition') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('American Dream', 'american-dream') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('American West', 'american-west') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Art', 'art') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Art vs life', 'art-vs-life') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Authenticity', 'authenticity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Beauty', 'beauty') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Belief', 'belief') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Betrayal', 'betrayal') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Books', 'books') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Bureaucracy', 'bureaucracy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Censorship', 'censorship') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Change', 'change') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Childhood', 'childhood') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Civilization', 'civilization') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Class', 'class') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Class struggle', 'class-struggle') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Colonialism', 'colonialism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Coming of age', 'coming-of-age') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Competition', 'competition') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Conflict', 'conflict') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Conformity', 'conformity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Consciousness', 'consciousness') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Consumerism', 'consumerism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Corporate power', 'corporate-power') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Corruption', 'corruption') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Cosmic scale', 'cosmic-scale') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Cosmos', 'cosmos') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Cost of power', 'cost-of-power') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Courage', 'courage') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Creation', 'creation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Crime', 'crime') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Culture', 'culture') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Cunning', 'cunning') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Cycle of violence', 'cycle-of-violence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Dark forest', 'dark-forest') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Death', 'death') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Deception', 'deception') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Deduction', 'deduction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Despair', 'despair') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Destiny', 'destiny') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Determinism', 'determinism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Deterrence', 'deterrence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Divine love', 'divine-love') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Doubt', 'doubt') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Duality', 'duality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Duty', 'duty') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Education', 'education') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Environmental catastrophe', 'environmental-catastrophe') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Ethics', 'ethics') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Evil', 'evil') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Exploitation', 'exploitation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Faith', 'faith') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Faith vs reason', 'faith-vs-reason') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Family', 'family') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Family legacy', 'family-legacy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Family secrets', 'family-secrets') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Fate', 'fate') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Father-son love', 'father-son-love') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Fear', 'fear') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Fear of the foreign', 'fear-of-the-foreign') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Female independence', 'female-independence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Female power', 'female-power') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Female solidarity', 'female-solidarity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('First contact', 'first-contact') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Folklore', 'folklore') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Free will', 'free-will') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Freedom', 'freedom') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Friendship', 'friendship') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Game theory', 'game-theory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Gender', 'gender') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Gender disguise', 'gender-disguise') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Gender dynamics', 'gender-dynamics') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Genius', 'genius') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Glory', 'glory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Good vs evil', 'good-vs-evil') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Governance', 'governance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Guilt', 'guilt') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Happiness', 'happiness') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Hedonism', 'hedonism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Heroism', 'heroism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('History', 'history') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Home', 'home') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Homecoming', 'homecoming') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Honor', 'honor') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Hope', 'hope') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Human nature', 'human-nature') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Human-machine merge', 'human-machine-merge') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Humor', 'humor') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Hypocrisy', 'hypocrisy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Idealism', 'idealism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Identity', 'identity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Illusion', 'illusion') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Imagination', 'imagination') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Immortality', 'immortality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Independence', 'independence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Individuality', 'individuality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Inheritance', 'inheritance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Innocence', 'innocence') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Isolation', 'isolation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Journey', 'journey') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Justice', 'justice') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Knowledge', 'knowledge') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Language', 'language') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Leadership', 'leadership') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Legacy', 'legacy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Legend', 'legend') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Libraries', 'libraries') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Literature', 'literature') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Logic', 'logic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Loneliness', 'loneliness') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Love', 'love') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Loyalty', 'loyalty') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Madness', 'madness') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Magic', 'magic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Marriage', 'marriage') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Meaning', 'meaning') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Meaning of life', 'meaning-of-life') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Media', 'media') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Memory', 'memory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Monstrosity', 'monstrosity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Moral ambiguity', 'moral-ambiguity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Moral courage', 'moral-courage') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Morality', 'morality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Mortality', 'mortality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Motherhood', 'motherhood') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Mythology', 'mythology') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Narrative', 'narrative') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Nature', 'nature') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Noir', 'noir') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Observation', 'observation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Obsession', 'obsession') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Oppression', 'oppression') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Paranoia', 'paranoia') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Philosophy', 'philosophy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Physics', 'physics') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Political intrigue', 'political-intrigue') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Political trauma', 'political-trauma') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Politics', 'politics') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Poverty', 'poverty') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Power', 'power') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Prejudice', 'prejudice') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Pride', 'pride') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Psychology', 'psychology') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Quest', 'quest') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Race', 'race') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Racism', 'racism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Reality', 'reality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Reason', 'reason') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Rebellion', 'rebellion') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Redemption', 'redemption') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Religion', 'religion') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Renewal', 'renewal') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Repression', 'repression') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Reproductive rights', 'reproductive-rights') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Resilience', 'resilience') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Responsibility', 'responsibility') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Revenge', 'revenge') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Revolution', 'revolution') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Robotics', 'robotics') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Sacrifice', 'sacrifice') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Satan', 'satan') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Science', 'science') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Science vs superstition', 'science-vs-superstition') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Self-discipline', 'self-discipline') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Self-reliance', 'self-reliance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Sexuality', 'sexuality') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Simplicity', 'simplicity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Sin', 'sin') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Slavery', 'slavery') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Social class', 'social-class') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Social convention', 'social-convention') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Social justice', 'social-justice') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Social reform', 'social-reform') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Society', 'society') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Solitude', 'solitude') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Space', 'space') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Stoicism', 'stoicism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Storytelling', 'storytelling') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Strategy', 'strategy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Superstition', 'superstition') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Surveillance', 'surveillance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Survival', 'survival') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Technology', 'technology') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Temptation', 'temptation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Time', 'time') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Totalitarianism', 'totalitarianism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Tradition', 'tradition') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Tragedy', 'tragedy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Transformation', 'transformation') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Trauma', 'trauma') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Trust', 'trust') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Truth', 'truth') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Universe', 'universe') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Victory', 'victory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Violence against women', 'violence-against-women') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('War', 'war') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Wealth', 'wealth') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Winter', 'winter') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.themes (name, slug) VALUES ('Wrath', 'wrath') ON CONFLICT (slug) DO NOTHING;

-- ====================================================================
-- 3. Insert tags (reuse existing)
-- ====================================================================

INSERT INTO public.tags (name, slug) VALUES ('Adventure', 'adventure') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Aestheticism', 'aestheticism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('African American', 'african-american') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Allegory', 'allegory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('American', 'american') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Anthropological', 'anthropological') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Anti-censorship', 'anti-censorship') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Anti-war', 'anti-war') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Atmospheric', 'atmospheric') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Award-winning', 'award-winning') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Bestseller', 'bestseller') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Bildungsroman', 'bildungsroman') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Books', 'books') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Broken Earth', 'broken-earth') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Brotherhood', 'brotherhood') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Children''s', 'children-s') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Chinese', 'chinese') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Chinese-inspired', 'chinese-inspired') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Christian allegory', 'christian-allegory') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Classic', 'classic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Comedy', 'comedy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Coming of age', 'coming-of-age') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Cosmic', 'cosmic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Crime', 'crime') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Cyberpunk', 'cyberpunk') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Dark', 'dark') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Dark fantasy', 'dark-fantasy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Dark humor', 'dark-humor') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Detective', 'detective') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Devastating', 'devastating') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Dramatic', 'dramatic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Dystopia', 'dystopia') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('English', 'english') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Epic', 'epic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Epic scale', 'epic-scale') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Epistolary', 'epistolary') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Erudite', 'erudite') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Family drama', 'family-drama') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Family saga', 'family-saga') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Female protagonist', 'female-protagonist') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Feminist', 'feminist') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Finale', 'finale') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('First contact', 'first-contact') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('First person', 'first-person') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Foundational', 'foundational') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('French', 'french') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('French Revolution', 'french-revolution') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Galactic', 'galactic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Gender exploration', 'gender-exploration') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Golden Age', 'golden-age') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Gothic', 'gothic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Great Depression', 'great-depression') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Greek', 'greek') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Greek myth', 'greek-myth') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Grimdark', 'grimdark') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Hacker', 'hacker') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Hacking', 'hacking') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Hard sci-fi', 'hard-sci-fi') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Heist', 'heist') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Hercule Poirot', 'hercule-poirot') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('High fantasy', 'high-fantasy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Historical', 'historical') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Horror', 'horror') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Hound', 'hound') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Iconic', 'iconic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Isolated setting', 'isolated-setting') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Italian', 'italian') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Jazz Age', 'jazz-age') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('LGBTQ+', 'lgbtq') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Latin American', 'latin-american') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Lyrical prose', 'lyrical-prose') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Magic', 'magic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Magic system', 'magic-system') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Magical realism', 'magical-realism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Medieval', 'medieval') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Metafiction', 'metafiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Middle grade', 'middle-grade') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Military', 'military') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Minimalist', 'minimalist') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Moral complexity', 'moral-complexity') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Multi-generational', 'multi-generational') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Multiple POV', 'multiple-pov') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Mystery', 'mystery') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Mythology', 'mythology') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Mythology retelling', 'mythology-retelling') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Nature', 'nature') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Noir', 'noir') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Nonlinear', 'nonlinear') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Opera', 'opera') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Orphan', 'orphan') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Philosophical', 'philosophical') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Philosophy', 'philosophy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Poetic', 'poetic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Poetry', 'poetry') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Political', 'political') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Political intrigue', 'political-intrigue') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Post-apocalyptic', 'post-apocalyptic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Psychological', 'psychological') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Pulitzer Prize', 'pulitzer-prize') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Puritan', 'puritan') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Quest', 'quest') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Quest narrative', 'quest-narrative') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Regency', 'regency') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Revenge', 'revenge') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Revolution', 'revolution') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Robots', 'robots') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Roman', 'roman') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Romance', 'romance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Russian', 'russian') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Russian folklore', 'russian-folklore') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Satirical', 'satirical') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('School', 'school') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Science fiction', 'science-fiction') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Second person', 'second-person') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Self-help', 'self-help') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Sequel', 'sequel') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Short novel', 'short-novel') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Short stories', 'short-stories') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Slow burn', 'slow-burn') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Social commentary', 'social-commentary') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Southern Gothic', 'southern-gothic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Space', 'space') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Spanish', 'spanish') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Standalone', 'standalone') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Stoicism', 'stoicism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Story within story', 'story-within-story') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Strategy', 'strategy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Surveillance', 'surveillance') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Swashbuckling', 'swashbuckling') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Swedish', 'swedish') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Symbolic', 'symbolic') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Thought experiment', 'thought-experiment') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Thriller', 'thriller') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Time travel', 'time-travel') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Tragedy', 'tragedy') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Transcendentalism', 'transcendentalism') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Twist ending', 'twist-ending') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Unique world', 'unique-world') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Vampire', 'vampire') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Victorian', 'victorian') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Visceral', 'visceral') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('War', 'war') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('War aftermath', 'war-aftermath') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Whaling', 'whaling') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Witty', 'witty') ON CONFLICT (slug) DO NOTHING;
INSERT INTO public.tags (name, slug) VALUES ('Worldbuilding', 'worldbuilding') ON CONFLICT (slug) DO NOTHING;

-- ====================================================================
-- 4. Insert books + junctions + book_details (reuse existing)
-- ====================================================================

SELECT setval('books_id_seq', COALESCE((SELECT max(id) FROM public.books), 1), true);

-- Mistborn: The Final Empire by Brandon Sanderson
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Mistborn: The Final Empire', 'Brandon Sanderson', 'In a world where ash falls from the sky and the sun is red, the Lord Ruler has reigned for a thousand years. Kelsier, a charismatic half-Skaa (peasant) Mistborn, returns from the Lord Ruler''s prison with a plan to overthrow the Final Empire. He assembles a crew of allomancers (magic users who burn metals for power) to execute a heist against the Lord Ruler''s treasury. Vin, a street urchin and skaa Mistborn, joins the crew and must learn to trust while infiltrating noble society. The novel subverts fantasy tropes — the dark lord won a thousand years ago, and the story is about rebellion, not a chosen one. Sanderson''s magic system (Allomancy) is precise and rule-based. Themes include oppression, class struggle, trust, and the morality of revolution.', 'open_library', 'OL15370730W', 'https://covers.openlibrary.org/b/id/8234432-L.jpg', 'Dark', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND g.slug = 'epic-fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'oppression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'rebellion'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'class-struggle'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'trust'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'magic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'heist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'magic-system'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'revolution'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'dark-fantasy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W' AND t.slug = 'unique-world'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370730W', 'https://openlibrary.org/works/OL15370730W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370730W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370730W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The First Law: Before They Are Hanged by Joe Abercrombie
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The First Law: Before They Are Hanged', 'Joe Abercrombie', 'The second book in The First Law trilogy. The war in the North intensifies as the Union faces invasion from the Northmen. Inquisitor Glokta is sent to the southern city of Dagoska to uncover a traitor. Meanwhile, Bayaz leads a quest to find the Seed, an ancient magical artifact, with Logen, Jezal, and the navigator Longfoot. The novel expands the world significantly, introducing new regions (the Old Empire, the South, the West) and deepening the moral complexity of every character. Abercrombie''s signature dark humor and cynical worldview are sharper here. Themes include the futility of war, the corruption of institutions, the gap between idealism and reality, and the impossibility of clean moral choices. The pacing is more varied than the first book, with political intrigue, military campaigns, and a quest narrative running in parallel.', 'open_library', 'OL15370734W', 'https://covers.openlibrary.org/b/id/8234435-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND g.slug = 'dark-fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'war'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'corruption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'idealism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'moral-ambiguity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'quest'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'grimdark'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'sequel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'multiple-pov'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'military'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W' AND t.slug = 'quest-narrative'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370734W', 'https://openlibrary.org/works/OL15370734W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370734W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370734W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Dragon Republic by R. F. Kuang
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Dragon Republic', 'R. F. Kuang', 'The sequel to The Poppy War. Rin has survived the war but is broken — addicted to opium, haunted by the Phoenix god, and pursued by enemies on all sides. She joins the Dragon Warlord, who seeks to overthrow the Empress and establish a republic. As Rin navigates political alliances, betrayals, and her own deteriorating mental state, the novel explores the aftermath of war and the difficulty of rebuilding. Kuang deepens the exploration of power, addiction, and trauma while introducing new political factions and military campaigns. The pacing is more measured than the first book, with greater focus on internal conflict and political maneuvering. Themes include revolution, trauma, addiction, and the moral cost of power.', 'open_library', 'OL15370736W', 'https://covers.openlibrary.org/b/id/8234437-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND g.slug = 'dark-fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND g.slug = 'military-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'revolution'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'trauma'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'addiction'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'political-intrigue'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'sequel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'war-aftermath'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'political-intrigue'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'dark-fantasy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W' AND t.slug = 'chinese-inspired'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370736W', 'https://openlibrary.org/works/OL15370736W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370736W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370736W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Burning God by R. F. Kuang
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Burning God', 'R. F. Kuang', 'The final book in The Poppy War trilogy. Rin returns to her home province to build a new army and confront the final enemy. The novel brings the trilogy''s themes to their devastating conclusion — the cost of revolution, the cycle of violence, and the impossibility of clean moral choices in war. Kuang does not shy away from the consequences of Rin''s actions, making this a punishing but powerful conclusion. The pacing accelerates toward a climactic confrontation that redefines the entire series. Themes include the cycle of violence, the cost of power, colonialism''s legacy, and the impossibility of moral purity in war.', 'open_library', 'OL15370737W', 'https://covers.openlibrary.org/b/id/8234438-L.jpg', 'Dark', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND g.slug = 'dark-fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND g.slug = 'military-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'cycle-of-violence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'revolution'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'colonialism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'moral-ambiguity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'finale'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'war'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'dark-fantasy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'chinese-inspired'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W' AND t.slug = 'moral-complexity'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370737W', 'https://openlibrary.org/works/OL15370737W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370737W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370737W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Invisible Life of Addie LaRue by V. E. Schwab
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Invisible Life of Addie LaRue', 'V. E. Schwab', 'In 1714 France, a young woman makes a desperate deal with a dark god to escape an arranged marriage. The god grants her immortality but curses her to be forgotten by everyone she meets. For 300 years, Addie LaRue lives as a ghost in human form — unable to leave a mark, unable to be remembered, unable to die. She travels the world, inspires art she can never claim, and is relentlessly pursued by the god who made the deal. Then, in 2014 New York, a young man in a bookstore remembers her name. Schwab''s prose is lyrical and melancholic, with a nonlinear structure that weaves between past and present. Themes include identity, memory, the desire to be remembered, the cost of freedom, and the relationship between art and the artist. The pacing is contemplative with bursts of emotional intensity.', 'open_library', 'OL15370739W', 'https://covers.openlibrary.org/b/id/8234440-L.jpg', 'Melancholic', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'memory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'freedom'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'art'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'immortality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W' AND t.slug = 'nonlinear'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370739W', 'https://openlibrary.org/works/OL15370739W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370739W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370739W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Circe by Madeline Miller
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Circe', 'Madeline Miller', 'A retelling of the myth of Circe, the witch of Aiaia from Homer''s Odyssey. Born to the sun god Helios and a nymph, Circe lacks her father''s power and her siblings'' confidence. She discovers her ability to transform rivals into monsters and is exiled to the island of Aiaia for using her magic against a fellow nymph. Over centuries of exile, Circe hones her witchcraft, encounters legendary figures (Odysseus, Daedalus, Medea, the Minotaur), and grapples with loneliness, motherhood, and the question of what it means to be powerful in a world ruled by gods. Miller''s prose is luminous and intimate, with a first-person voice that makes the ancient myth feel immediate. Themes include female power, isolation, transformation, the cost of immortality, and the relationship between gods and mortals.', 'open_library', 'OL15370740W', 'https://covers.openlibrary.org/b/id/8234441-L.jpg', 'Lyrical', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND g.slug = 'mythology'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'female-power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'isolation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'transformation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'immortality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'motherhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'mythology-retelling'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'greek-myth'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370740W', 'https://openlibrary.org/works/OL15370740W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370740W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370740W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Song of Achilles by Madeline Miller
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Song of Achilles', 'Madeline Miller', 'A retelling of the Iliad from the perspective of Patroclus, Achilles'' companion and lover. The novel traces their relationship from childhood through the Trojan War, exploring the bond between two men in a world defined by glory, honor, and fate. Miller''s prose is achingly beautiful, with a first-person voice that conveys both tenderness and tragedy. The novel reimagines the mythological hero as a deeply human figure — brilliant, proud, and ultimately doomed by his own hubris. Themes include love, fate, glory, the cost of heroism, and the relationship between mortals and gods. The pacing builds slowly toward the inevitable tragedy of the Trojan War, with the emotional weight of the final chapters lingering long after reading.', 'open_library', 'OL15370741W', 'https://covers.openlibrary.org/b/id/8234442-L.jpg', 'Melancholic', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND g.slug = 'mythology'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'fate'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'glory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'heroism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'tragedy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'mythology-retelling'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'lgbtq'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'greek-myth'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370741W', 'https://openlibrary.org/works/OL15370741W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370741W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370741W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Neuromancer by William Gibson
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Neuromancer', 'William Gibson', 'Case is a washed-up computer hacker who lost his ability to jack into the matrix (cyberspace) after a botched job. A mysterious employer offers to fix his nervous system in exchange for one last job: helping Molly, a razor-bladed street samurai, steal a construct from a powerful AI. The novel coined the term ''cyberspace'' and defined the cyberpunk genre. Gibson''s prose is dense, hallucinatory, and noir-inflected, with a fragmented narrative style that mirrors the disjointed, high-tech world. Themes include the merging of human and machine, corporate power, the commodification of experience, and the nature of consciousness. The pacing is fast and disorienting, with a noir atmosphere of paranoia and betrayal.', 'open_library', 'OL15370744W', 'https://covers.openlibrary.org/b/id/8234445-L.jpg', 'Dark', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND g.slug = 'cyberpunk'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'technology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'corporate-power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'consciousness'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'human-machine-merge'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'noir'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'cyberpunk'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'hacking'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'noir'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'dystopia'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370744W', 'https://openlibrary.org/works/OL15370744W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370744W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370744W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Left Hand of Darkness by Ursula K. Le Guin
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Left Hand of Darkness', 'Ursula K. Le Guin', 'Genly Ai, an envoy from the Ekumen (a galactic confederation), is sent to the planet Gethen to persuade its inhabitants to join. Gethenians are ambisexual — they have no fixed gender, becoming male or female only during a monthly mating cycle. Ai''s mission is complicated by political intrigue, cultural misunderstandings, and his own inability to comprehend a society without fixed gender roles. Le Guin''s prose is elegant and anthropological, with a focus on worldbuilding and cultural exploration. Themes include gender, sexuality, politics, loneliness, and the nature of trust. The novel is a thought experiment in gender and society, asking what a world without fixed gender would look like. Pacing is contemplative and deliberate.', 'open_library', 'OL15370746W', 'https://covers.openlibrary.org/b/id/8234447-L.jpg', 'Thoughtful', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'gender'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'politics'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'culture'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'trust'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'loneliness'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'anthropological'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'gender-exploration'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'slow-burn'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W' AND t.slug = 'thought-experiment'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370746W', 'https://openlibrary.org/works/OL15370746W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370746W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370746W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Kindred by Octavia E. Butler
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Kindred', 'Octavia E. Butler', 'Dana, a modern Black woman, is repeatedly pulled back in time to antebellum Maryland, where she must save the life of a white slaveholder''s son — her ancestor — to ensure her own existence. The novel is a visceral exploration of slavery, survival, and the psychological damage of oppression. Butler''s prose is spare and direct, with a first-person voice that conveys Dana''s horror and helplessness. The time travel is unexplained and involuntary, serving as a mechanism to force Dana (and the reader) to confront the reality of slavery. Themes include the legacy of slavery, survival, power dynamics, the impossibility of moral purity under oppression, and the psychological cost of survival. The pacing is urgent and relentless.', 'open_library', 'OL15370747W', 'https://covers.openlibrary.org/b/id/8234448-L.jpg', 'Dark', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'slavery'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'survival'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'legacy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'race'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'time-travel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'african-american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'visceral'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370747W', 'https://openlibrary.org/works/OL15370747W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370747W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370747W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Fifth Season by N. K. Jemisin
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Fifth Season', 'N. K. Jemisin', 'On a planet called the Stillness, catastrophic geological events occur every few centuries. Orogenes are people who can control seismic activity — feared and enslaved by the dominant empire. The novel follows three orogene women: Essun, searching for her missing daughter; Syenite, on a mission with a powerful orogene mentor; and Damaya, a child being trained at the Fulcrum academy. Jemisin''s prose is innovative, with a second-person narrative for Essun''s chapters and a shifting timeline that converges. The worldbuilding is intricate (geological magic, societal structures, apocalyptic cycles). Themes include oppression, motherhood, environmental catastrophe, identity, and the cost of power. The pacing is deliberate and builds to devastating revelations.', 'open_library', 'OL15370748W', 'https://covers.openlibrary.org/b/id/8234449-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'oppression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'environmental-catastrophe'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'motherhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'broken-earth'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'multiple-pov'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'second-person'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'unique-world'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370748W', 'https://openlibrary.org/works/OL15370748W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370748W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370748W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Obelisk Gate by N. K. Jemisin
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Obelisk Gate', 'N. K. Jemisin', 'The second book in The Broken Earth trilogy. Essun has found refuge in an underground community led by an ancient orogene. Meanwhile, her daughter Nassun is being trained by Schaffa, the former guardian who once controlled Essun. The novel deepens the world''s mythology, revealing the origins of the obelisks (ancient floating monuments) and the true nature of the Stillness''s geological instability. Jemisin''s prose remains innovative, with the second-person voice continuing for Essun. Themes include motherhood, sacrifice, the cycle of oppression, and the question of whether the world can be saved or must be destroyed and rebuilt. The pacing is more contemplative than the first book, with greater focus on character relationships.', 'open_library', 'OL15370749W', 'https://covers.openlibrary.org/b/id/8234450-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'motherhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'oppression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'cycle-of-violence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'sequel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'broken-earth'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'multiple-pov'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'unique-world'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370749W', 'https://openlibrary.org/works/OL15370749W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370749W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370749W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Stone Sky by N. K. Jemisin
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Stone Sky', 'N. K. Jemisin', 'The final book in The Broken Earth trilogy. Essun and Nassun''s paths converge as the end of the world approaches. The novel reveals the full history of the Stillness — why the seasons occur, what the obelisks are, and the true cost of orogenic power. Jemisin''s trilogy conclusion is devastating and powerful, refusing easy resolutions. The second-person voice continues, and the narrative structure becomes even more experimental. Themes include the cycle of oppression, the cost of survival, motherhood, sacrifice, and the possibility of renewal. The pacing accelerates toward a climactic confrontation that redefines the entire series. Content warnings: child death, violence.', 'open_library', 'OL15370750W', 'https://covers.openlibrary.org/b/id/8234451-L.jpg', 'Dark', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'oppression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'motherhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'renewal'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'cost-of-power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'finale'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'broken-earth'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'multiple-pov'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W' AND t.slug = 'devastating'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370750W', 'https://openlibrary.org/works/OL15370750W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370750W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370750W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Bear and the Nightingale by Katherine Arden
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Bear and the Nightingale', 'Katherine Arden', 'In medieval Russia, a young girl named Vasilisa can see the household spirits that protect her village from the harsh winter and dark forces. When her new stepmother forbids the old pagan rituals, the village''s protective spirits weaken, and a dark frost demon begins to prey on the community. Vasilisa must embrace her gift and her wild, unconventional nature to save her family. Arden''s prose is atmospheric and folkloric, drawing on Russian fairy tales (particularly the story of Frost, or Morozko). Themes include the tension between Christianity and pagan traditions, female independence, the power of belief, and the relationship between humans and nature. The pacing is measured and atmospheric, with a slow build to a tense confrontation.', 'open_library', 'OL15370751W', 'https://covers.openlibrary.org/b/id/8234452-L.jpg', 'Atmospheric', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'folklore'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'female-independence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'religion'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'winter'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'russian-folklore'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'atmospheric'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'slow-burn'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W' AND t.slug = 'mythology'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370751W', 'https://openlibrary.org/works/OL15370751W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370751W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370751W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Girl in the Tower by Katherine Arden
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Girl in the Tower', 'Katherine Arden', 'The sequel to The Bear and the Nightingale. Vasilisa, now a young woman, disguises herself as a boy and rides out to see the world. She becomes entangled in Moscow''s political intrigue when the Grand Prince discovers her skills and she must maintain her disguise while navigating court politics, bandit raids, and the growing threat of the frost demon. Arden expands the world beyond the village, introducing the politics of medieval Moscow and the complex relationship between Vasilisa and her brother, a priest. Themes include gender disguise, political intrigue, independence, and the cost of freedom. The pacing is more active than the first book, with greater emphasis on action and political maneuvering.', 'open_library', 'OL15370752W', 'https://covers.openlibrary.org/b/id/8234453-L.jpg', 'Atmospheric', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'gender-disguise'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'political-intrigue'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'independence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'freedom'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'family'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'sequel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'russian-folklore'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'political-intrigue'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W' AND t.slug = 'atmospheric'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370752W', 'https://openlibrary.org/works/OL15370752W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370752W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370752W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Winter of the Witch by Katherine Arden
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Winter of the Witch', 'Katherine Arden', 'The final book in the Winternight Trilogy. Vasilisa must confront both the dark forces threatening Moscow and the political machinations of the Grand Prince''s court. The novel brings together the trilogy''s themes — the tension between Christianity and paganism, female independence, the relationship between humans and nature — in a climactic confrontation. Arden''s prose remains atmospheric and folkloric, with the Russian winter setting as vivid as ever. The trilogy''s emotional arc concludes with Vasilisa finding her place between the human and magical worlds. Themes include sacrifice, identity, the power of belief, and the relationship between tradition and change.', 'open_library', 'OL15370753W', 'https://covers.openlibrary.org/b/id/8234454-L.jpg', 'Atmospheric', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'belief'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'tradition'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'change'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'finale'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'russian-folklore'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'atmospheric'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W' AND t.slug = 'mythology'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370753W', 'https://openlibrary.org/works/OL15370753W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370753W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370753W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Night Circus by Erin Morgenstern
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Night Circus', 'Erin Morgenstern', 'Le Cirque des Rêves — the Circus of Dreams — arrives without warning, open only at night, filled with impossible tents and magical performers. Behind the scenes, two young magicians, Celia and Marco, are bound in a competition orchestrated by their mentors. The competition has no clear rules, no clear end, and no clear winner — only a growing love between the competitors that threatens everything. Morgenstern''s prose is lush, sensory, and dreamlike, with a nonlinear narrative that weaves between timelines. The novel is as much about atmosphere and aesthetic as plot. Themes include magic, love, competition, free will vs. destiny, and the power of imagination. The pacing is slow and immersive, building a sense of wonder rather than urgency.', 'open_library', 'OL15370754W', 'https://covers.openlibrary.org/b/id/8234455-L.jpg', 'Lyrical', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'magic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'competition'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'destiny'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'imagination'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'atmospheric'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W' AND t.slug = 'nonlinear'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370754W', 'https://openlibrary.org/works/OL15370754W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370754W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370754W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Starless Sea by Erin Morgenstern
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Starless Sea', 'Erin Morgenstern', 'Zachary Ezra Rawlins, a graduate student, discovers a mysterious book in his university library that contains a story from his own childhood. This leads him to a secret underground world — a vast, labyrinthine library of stories beneath the earth, where stories are alive and the Harbor on the Starless Sea guards the world''s narratives. The novel is a love letter to storytelling itself, with nested narratives, symbolic imagery, and a dreamlike atmosphere. Morgenstern''s prose is even more ornate and layered than The Night Circus. Themes include the power of stories, fate, love, and the relationship between readers and narratives. The pacing is slow and immersive, with a sense of wonder that builds throughout.', 'open_library', 'OL15370755W', 'https://covers.openlibrary.org/b/id/8234456-L.jpg', 'Lyrical', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'storytelling'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'fate'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'libraries'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'mythology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'atmospheric'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'nonlinear'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W' AND t.slug = 'story-within-story'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370755W', 'https://openlibrary.org/works/OL15370755W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370755W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370755W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Lord of the Rings by J. R. R. Tolkien
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Lord of the Rings', 'J. R. R. Tolkien', 'The epic quest to destroy the One Ring, forged by the Dark Lord Sauron. Frodo Baggins, a hobbit, inherits the Ring and must carry it to Mount Doom in Mordor to destroy it. He is joined by the Fellowship of the Ring — Aragorn, Gandalf, Legolas, Gimli, Boromir, Sam, Merry, and Pippin. The novel is the foundational work of modern fantasy, with elaborate worldbuilding (languages, mythology, history), themes of good vs. evil, the corrupting influence of power, friendship, sacrifice, and the fading of magic. Tolkien''s prose is archaic and elevated, with a slow, deliberate pacing that builds to epic climaxes. The three volumes (The Fellowship of the Ring, The Two Towers, The Return of the King) form a single continuous narrative.', 'open_library', 'OL15370756W', 'https://covers.openlibrary.org/b/id/8234457-L.jpg', 'Epic', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND g.slug = 'epic-fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'friendship'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'quest'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'high-fantasy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W' AND t.slug = 'worldbuilding'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370756W', 'https://openlibrary.org/works/OL15370756W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370756W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370756W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Harry Potter and the Sorcerer's Stone by J. K. Rowling
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Harry Potter and the Sorcerer''s Stone', 'J. K. Rowling', 'Harry Potter, an orphan raised by his cruel aunt and uncle, discovers on his eleventh birthday that he is a wizard. He is invited to attend Hogwarts School of Witchcraft and Wizardry, where he makes friends (Ron Weasley, Hermione Granger), learns magic, and discovers that the dark wizard Voldemort killed his parents and wants to kill him too. The novel is a coming-of-age story wrapped in a mystery, with a richly imagined magical world (houses, spells, creatures, Quidditch). Rowling''s prose is accessible and witty, with a fast pacing that builds to a climactic confrontation. Themes include friendship, courage, the power of love, the importance of choice, and the battle between good and evil.', 'open_library', 'OL15370757W', 'https://covers.openlibrary.org/b/id/8234458-L.jpg', 'Whimsical', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND g.slug = 'young-adult'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'friendship'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'courage'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'magic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'coming-of-age'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'school'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'magic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'middle-grade'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'coming-of-age'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W' AND t.slug = 'bestseller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370757W', 'https://openlibrary.org/works/OL15370757W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370757W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370757W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Chronicles of Narnia: The Lion, the Witch and the Wardrobe by C. S. Lewis
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Chronicles of Narnia: The Lion, the Witch and the Wardrobe', 'C. S. Lewis', 'Four siblings — Peter, Susan, Edmund, and Lucy — discover the magical world of Narnia through a wardrobe. Narnia is ruled by the White Witch, who has cursed the land with eternal winter. With the help of Aslan, the great lion, the children must defeat the Witch and restore Narnia. Lewis''s prose is clear and accessible, with a fairy-tale tone. The novel is an allegory for Christian theology (Aslan as Christ, the Witch as Satan, Edmund as Judas), but works as a standalone adventure. Themes include good vs. evil, sacrifice, redemption, faith, and the power of innocence. The pacing is brisk, with a clear quest structure.', 'open_library', 'OL15370759W', 'https://covers.openlibrary.org/b/id/8234460-L.jpg', 'Whimsical', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND g.slug = 'children-s'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'faith'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'magic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'christian-allegory'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'children-s'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'quest'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W' AND t.slug = 'magic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370759W', 'https://openlibrary.org/works/OL15370759W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370759W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370759W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Handmaid's Tale by Margaret Atwood
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Handmaid''s Tale', 'Margaret Atwood', 'In the Republic of Gilead, a totalitarian theocracy that has overthrown the United States, fertile women (Handmaids) are forced to bear children for the ruling class. Offred, a Handmaid, navigates her daily life of surveillance, ritualized rape, and oppression while remembering her past life as a free woman with a husband and daughter. Atwood''s prose is precise, controlled, and devastating, with a first-person voice that conveys both numbness and buried rage. The novel is a cautionary tale about the erosion of women''s rights and the dangers of religious fundamentalism. Themes include reproductive rights, totalitarianism, the weaponization of religion, female solidarity, and the power of language and memory. The pacing is slow and claustrophobic, mirroring Offred''s confined existence.', 'open_library', 'OL15370760W', 'https://covers.openlibrary.org/b/id/8234461-L.jpg', 'Dark', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND g.slug = 'dystopia'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'totalitarianism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'reproductive-rights'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'female-solidarity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'memory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'oppression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'dystopia'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'feminist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'political'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W' AND t.slug = 'dark'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370760W', 'https://openlibrary.org/works/OL15370760W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370760W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370760W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- 1984 by George Orwell
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('1984', 'George Orwell', 'Winston Smith lives in Airstrip One (formerly Great Britain), a province of Oceania, a totalitarian superstate ruled by Big Brother and the Party. The Party controls everything — history, language (Newspeak), thought — through surveillance, propaganda, and the Thought Police. Winston works at the Ministry of Truth, rewriting history, and secretly begins to question the Party''s reality. Orwell''s prose is direct and unadorned, with a narrative style that mirrors the bleakness of the world. The novel is the definitive exploration of totalitarianism, surveillance, and the manipulation of truth. Themes include the power of language, the destruction of individuality, the nature of truth, and the impossibility of resistance in a perfectly controlled society. The pacing is deliberate, building to a devastating climax.', 'open_library', 'OL15370761W', 'https://covers.openlibrary.org/b/id/8234462-L.jpg', 'Dark', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND g.slug = 'dystopia'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'totalitarianism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'surveillance'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'truth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'language'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'individuality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'dystopia'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'political'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'surveillance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370761W', 'https://openlibrary.org/works/OL15370761W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370761W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370761W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Brave New World by Aldous Huxley
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Brave New World', 'Aldous Huxley', 'In a future World State, society is engineered for stability and happiness through genetic caste systems, hypnopaedia (sleep-teaching), and the drug soma. Bernard Marx, an Alpha-Plus misfit, visits a Savage Reservation and brings back John, a man raised outside the World State. John''s encounter with the World State''s hedonistic, consumerist culture leads to tragedy. Huxley''s prose is satirical and philosophical, with a tone that is more cerebral than visceral. The novel explores the tension between freedom and security, the cost of happiness, the dangers of consumerism, and the role of suffering in human growth. The pacing is measured, with extended philosophical dialogues. Themes include conformity, technology, freedom, happiness vs. meaning, and the cost of stability.', 'open_library', 'OL15370762W', 'https://covers.openlibrary.org/b/id/8234463-L.jpg', 'Thoughtful', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND g.slug = 'dystopia'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'conformity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'technology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'freedom'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'happiness'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'consumerism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'dystopia'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'satirical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W' AND t.slug = 'political'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370762W', 'https://openlibrary.org/works/OL15370762W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370762W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370762W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Fahrenheit 451 by Ray Bradbury
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Fahrenheit 451', 'Ray Bradbury', 'Guy Montag is a fireman whose job is to burn books in a future society where reading is illegal and television dominates. When Montag meets Clarisse, a free-spirited young woman, he begins to question his purpose and secretly starts reading. His awakening leads him into conflict with his wife Mildred, his fire captain Beatty, and the state. Bradbury''s prose is poetic and passionate, with a lyrical quality that elevates the narrative. The novel is a love letter to books and a warning against censorship, conformity, and the numbing effects of mass media. Themes include censorship, the value of literature, conformity, the dangers of technology, and the power of memory. The pacing is urgent and builds to a dramatic climax.', 'open_library', 'OL15370763W', 'https://covers.openlibrary.org/b/id/8234464-L.jpg', 'Poetic', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND g.slug = 'dystopia'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'censorship'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'literature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'conformity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'memory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'technology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'dystopia'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'books'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'poetic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W' AND t.slug = 'anti-censorship'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370763W', 'https://openlibrary.org/works/OL15370763W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370763W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370763W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Road by Cormac McCarthy
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Road', 'Cormac McCarthy', 'A father and his young son travel through a post-apocalyptic America, pushing a shopping cart with their meager possessions. The world is gray, cold, and empty — ash covers everything, and the remaining humans are either desperate survivors or cannibals. The father''s sole purpose is to keep his son alive and reach the coast. McCarthy''s prose is spare, haunting, and almost biblical in its cadence, with no quotation marks and minimal punctuation. The novel is a meditation on love, survival, and the question of whether goodness can persist in a world stripped of civilization. Themes include father-son love, survival, the nature of goodness, hope in despair, and the end of civilization. The pacing is slow and relentless, with a sense of inevitable doom.', 'open_library', 'OL15370764W', 'https://covers.openlibrary.org/b/id/8234465-L.jpg', 'Dark', 'Slow', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND g.slug = 'post-apocalyptic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'survival'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'father-son-love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'hope'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'civilization'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'despair'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'post-apocalyptic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'minimalist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'dark'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W' AND t.slug = 'standalone'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370764W', 'https://openlibrary.org/works/OL15370764W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370764W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370764W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Beloved by Toni Morrison
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Beloved', 'Toni Morrison', 'Sethe, an escaped slave living in post-Civil War Ohio, is haunted by the ghost of her daughter Beloved, whom she killed to prevent her from being taken back into slavery. When a young woman appears claiming to be Beloved, Sethe''s life unravels as the past refuses to stay buried. Morrison''s prose is dense, poetic, and challenging, with a nonlinear structure that mirrors the trauma it depicts. The novel is a meditation on the legacy of slavery, the cost of freedom, and the way trauma echoes through generations. Themes include slavery''s legacy, motherhood, memory, trauma, and the haunting of the past. The pacing is slow and layered, requiring close reading. Content warnings: infanticide, slavery, violence.', 'open_library', 'OL15370765W', 'https://covers.openlibrary.org/b/id/8234466-L.jpg', 'Dark', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'slavery'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'motherhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'trauma'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'memory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'freedom'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'african-american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'poetic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'nonlinear'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W' AND t.slug = 'pulitzer-prize'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370765W', 'https://openlibrary.org/works/OL15370765W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370765W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370765W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Great Gatsby by F. Scott Fitzgerald
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Great Gatsby', 'F. Scott Fitzgerald', 'Nick Carraway narrates the story of Jay Gatsby, a mysterious millionaire who throws extravagant parties on Long Island in the summer of 1922. Gatsby is obsessed with reuniting with Daisy Buchanan, his former lover who is now married to the wealthy and unfaithful Tom Buchanan. Fitzgerald''s prose is elegant, lyrical, and precise, capturing the Jazz Age with both glamour and critique. The novel is a meditation on the American Dream — its promise and its corruption. Themes include the American Dream, class, obsession, illusion vs. reality, and the emptiness of wealth. The pacing is deliberate, building to a tragic climax. The novel is short but dense with symbolism and imagery.', 'open_library', 'OL15370766W', 'https://covers.openlibrary.org/b/id/8234467-L.jpg', 'Melancholic', 'Moderate', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'american-dream'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'class'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'obsession'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'illusion'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'wealth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'jazz-age'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'tragedy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'lyrical-prose'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W' AND t.slug = 'short-novel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370766W', 'https://openlibrary.org/works/OL15370766W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370766W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370766W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- To Kill a Mockingbird by Harper Lee
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('To Kill a Mockingbird', 'Harper Lee', 'Scout Finch narrates her childhood in Maycomb, Alabama, during the Great Depression. Her father, Atticus Finch, is a lawyer defending Tom Robinson, a Black man falsely accused of raping a white woman. The novel explores racism, justice, moral courage, and the loss of innocence through a child''s eyes. Lee''s prose is warm, accessible, and deeply human, with a first-person voice that captures Scout''s growing awareness of injustice. Themes include racism, justice, moral courage, innocence, and the nature of good and evil. The pacing is deliberate, building to a courtroom climax and a violent aftermath. The novel is both a coming-of-age story and a social commentary.', 'open_library', 'OL15370767W', 'https://covers.openlibrary.org/b/id/8234468-L.jpg', 'Warm', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'racism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'moral-courage'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'innocence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'childhood'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'southern-gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'coming-of-age'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370767W', 'https://openlibrary.org/works/OL15370767W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370767W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370767W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- One Hundred Years of Solitude by Gabriel García Márquez
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('One Hundred Years of Solitude', 'Gabriel García Márquez', 'The multi-generational saga of the Buendía family in the fictional town of Macondo, from its founding to its destruction. The novel blends magical realism with historical fiction, depicting wars, revolutions, love, madness, and the cyclical nature of history. García Márquez''s prose is lush, circular, and mythic, with a narrative style that mirrors the town''s rise and fall. Themes include solitude, the cyclical nature of history, love and passion, the burden of the past, and the relationship between memory and reality. The pacing is sweeping and episodic, spanning seven generations. The novel is a cornerstone of Latin American literature and magical realism.', 'open_library', 'OL15370768W', 'https://covers.openlibrary.org/b/id/8234469-L.jpg', 'Lyrical', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND g.slug = 'magical-realism'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'solitude'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'history'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'family'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'memory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'magic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'magical-realism'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'multi-generational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'latin-american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370768W', 'https://openlibrary.org/works/OL15370768W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370768W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370768W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Name of the Rose by Umberto Eco
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Name of the Rose', 'Umberto Eco', 'In 1327, Franciscan friar William of Baskerville and his novice Adso arrive at a wealthy Italian monastery where a series of murders is occurring. William, a former inquisitor, uses logic and deduction to investigate, uncovering a conspiracy involving a forbidden book in the monastery''s labyrinthine library. Eco''s prose is dense, erudite, and playful, with extensive historical and philosophical digressions. The novel is a murder mystery wrapped in a semiotic thriller, exploring the tension between faith and reason, the power of books, and the nature of truth. Themes include knowledge, power, faith vs. reason, heresy, and the limits of interpretation. The pacing is deliberate and intellectual, with a slow build to a dramatic climax.', 'open_library', 'OL15370769W', 'https://covers.openlibrary.org/b/id/8234470-L.jpg', 'Thoughtful', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'knowledge'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'faith-vs-reason'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'truth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'books'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'medieval'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'erudite'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370769W', 'https://openlibrary.org/works/OL15370769W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370769W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370769W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Gone Girl by Gillian Flynn
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Gone Girl', 'Gillian Flynn', 'On their fifth wedding anniversary, Nick Dunne''s wife Amy disappears. As the police investigation unfolds, Nick becomes the prime suspect. The novel is told in alternating perspectives — Nick''s present-day account and Amy''s diary entries — revealing a marriage built on lies, manipulation, and mutual resentment. Flynn''s prose is sharp, darkly funny, and psychologically acute, with a plot that twists and turns. The novel subverts the thriller genre by making both protagonists deeply unlikeable. Themes include marriage, media manipulation, gender dynamics, the performance of identity, and the toxicity of relationships. The pacing is propulsive, with a mid-book twist that recontextualizes everything.', 'open_library', 'OL15370770W', 'https://covers.openlibrary.org/b/id/8234471-L.jpg', 'Dark', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND g.slug = 'thriller'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'marriage'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'deception'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'media'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'gender-dynamics'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'thriller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'psychological'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'twist-ending'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'dark-humor'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W' AND t.slug = 'bestseller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370770W', 'https://openlibrary.org/works/OL15370770W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370770W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370770W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Girl with the Dragon Tattoo by Stieg Larsson
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Girl with the Dragon Tattoo', 'Stieg Larsson', 'Mikael Blomkvist, a disgraced financial journalist, is hired by a wealthy industrialist to investigate the disappearance of his niece 40 years ago. He is aided by Lisbeth Salander, a brilliant but troubled hacker with a photographic memory and a dark past. The novel is a complex mystery that delves into Swedish society, corporate corruption, and violence against women. Larsson''s prose is detailed and methodical, with a slow build that rewards patience. Themes include corruption, violence against women, justice, family secrets, and the power of truth. The pacing is slow initially but accelerates toward a tense climax. Content warnings: sexual violence, abuse.', 'open_library', 'OL15370771W', 'https://covers.openlibrary.org/b/id/8234472-L.jpg', 'Dark', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND g.slug = 'thriller'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'corruption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'violence-against-women'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'family-secrets'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'truth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'thriller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'hacker'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'swedish'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W' AND t.slug = 'dark'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370771W', 'https://openlibrary.org/works/OL15370771W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370771W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370771W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- And Then There Were None by Agatha Christie
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('And Then There Were None', 'Agatha Christie', 'Ten strangers are invited to a remote island by an unknown host. One by one, they are murdered, following the pattern of a nursery rhyme. The novel is a masterclass in suspense and misdirection, with a plot that tightens like a noose. Christie''s prose is precise and economical, with a focus on plot mechanics over character depth. The novel is the best-selling mystery novel of all time. Themes include justice, guilt, deception, and the nature of evil. The pacing is relentless, with each chapter bringing a new death and increasing paranoia. The ending is a classic Christie twist that recontextualizes everything.', 'open_library', 'OL15370772W', 'https://covers.openlibrary.org/b/id/8234473-L.jpg', 'Dark', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND g.slug = 'thriller'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'guilt'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'deception'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'paranoia'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'twist-ending'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'isolated-setting'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W' AND t.slug = 'bestseller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370772W', 'https://openlibrary.org/works/OL15370772W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370772W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370772W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Murder of Roger Ackroyd by Agatha Christie
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Murder of Roger Ackroyd', 'Agatha Christie', 'Hercule Poirot, retired in a small English village, is called upon to investigate the murder of a wealthy man. The novel is famous for its unreliable narrator and its groundbreaking twist ending that redefined the detective genre. Christie''s prose is precise and economical, with a focus on clues and misdirection. The novel is considered one of the greatest detective stories ever written. Themes include truth, deception, the nature of narrative, and the limits of deduction. The pacing is measured, with a steady accumulation of clues leading to a shocking revelation.', 'open_library', 'OL15370773W', 'https://covers.openlibrary.org/b/id/8234474-L.jpg', 'Thoughtful', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'truth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'deception'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'narrative'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'deduction'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'hercule-poirot'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'twist-ending'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W' AND t.slug = 'golden-age'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370773W', 'https://openlibrary.org/works/OL15370773W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370773W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370773W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- East of Eden by John Steinbeck
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('East of Eden', 'John Steinbeck', 'The saga of two families — the Trasks and the Hamiltons — in California''s Salinas Valley, spanning three generations. The novel reimagines the biblical story of Cain and Abel through the lives of Adam Trask and his sons Cal and Aron. Steinbeck''s prose is powerful, lyrical, and deeply human, with a narrative voice that is both epic and intimate. The novel explores the nature of good and evil, the freedom to choose one''s destiny, the burden of family legacy, and the possibility of redemption. Themes include free will, good vs. evil, family legacy, redemption, and the American West. The pacing is sweeping, spanning decades with a focus on character development.', 'open_library', 'OL15370774W', 'https://covers.openlibrary.org/b/id/8234475-L.jpg', 'Warm', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'free-will'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'family-legacy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'american-west'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'family-saga'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370774W', 'https://openlibrary.org/works/OL15370774W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370774W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370774W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Grapes of Wrath by John Steinbeck
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Grapes of Wrath', 'John Steinbeck', 'The Joad family, tenant farmers from Oklahoma, are driven off their land by drought and the Dust Bowl. They migrate to California in search of work, only to find exploitation, poverty, and despair. Steinbeck''s prose is powerful and empathetic, with a narrative style that shifts between the Joads'' personal story and broader social commentary. The novel is a devastating portrait of the Great Depression and the migrant experience. Themes include poverty, exploitation, family, resilience, social justice, and the American Dream. The pacing is deliberate, building to a powerful and ambiguous ending. The novel won the Pulitzer Prize and was a key factor in Steinbeck''s Nobel Prize.', 'open_library', 'OL15370775W', 'https://covers.openlibrary.org/b/id/8234476-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'poverty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'exploitation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'family'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'resilience'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'social-justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'great-depression'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'pulitzer-prize'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370775W', 'https://openlibrary.org/works/OL15370775W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370775W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370775W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Catcher in the Rye by J. D. Salinger
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Catcher in the Rye', 'J. D. Salinger', 'Holden Caulfield, a disaffected teenager, is expelled from his prep school and wanders New York City for three days before going home. The novel is told in Holden''s distinctive first-person voice — cynical, observant, and deeply alienated. Salinger''s prose captures the voice of adolescence with precision and empathy. The novel is a meditation on alienation, innocence, and the transition from childhood to adulthood. Themes include alienation, innocence, identity, authenticity, and the loss of childhood. The pacing is conversational and meandering, mirroring Holden''s wandering. The novel''s influence on American literature and culture is immense.', 'open_library', 'OL15370776W', 'https://covers.openlibrary.org/b/id/8234477-L.jpg', 'Witty', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'alienation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'innocence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'authenticity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'adolescence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'coming-of-age'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'first-person'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W' AND t.slug = 'iconic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370776W', 'https://openlibrary.org/works/OL15370776W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370776W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370776W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Slaughterhouse-Five by Kurt Vonnegut
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Slaughterhouse-Five', 'Kurt Vonnegut', 'Billy Pilgrim becomes ''unstuck in time,'' experiencing moments from his life in random order, including his time as a POW in Dresden during the firebombing. The novel blends science fiction, autobiography, and dark humor. Vonnegut''s prose is simple, direct, and devastating, with a repetitive refrain (''So it goes'') that underscores the inevitability of death. The novel is an anti-war statement that refuses to glorify combat. Themes include war, time, free will, death, and the absurdity of existence. The pacing is nonlinear and episodic, mirroring Billy''s fractured experience. The novel is both a personal reckoning and a universal statement about the horror of war.', 'open_library', 'OL15370777W', 'https://covers.openlibrary.org/b/id/8234478-L.jpg', 'Dark', 'Moderate', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND g.slug = 'anti-war'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'war'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'time'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'death'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'free-will'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'absurdity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'anti-war'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'satirical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'nonlinear'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W' AND t.slug = 'iconic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370777W', 'https://openlibrary.org/works/OL15370777W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370777W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370777W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Hitchhiker's Guide to the Galaxy by Douglas Adams
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Hitchhiker''s Guide to the Galaxy', 'Douglas Adams', 'Arthur Dent is saved from Earth''s destruction by his friend Ford Prefect, an alien researcher for the titular guide. They hitchhike through space, encountering the two-headed Zaphod Beeblebrox, the depressed robot Marvin, and the answer to life, the universe, and everything (42). Adams''s prose is witty, absurd, and satirical, with a comedic voice that masks deeper philosophical questions. The novel is a comedy of errors set against a vast, indifferent universe. Themes include the absurdity of existence, the search for meaning, bureaucracy, and the human tendency to overcomplicate things. The pacing is fast and chaotic, with frequent tangents and digressions.', 'open_library', 'OL15370778W', 'https://covers.openlibrary.org/b/id/8234479-L.jpg', 'Humorous', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND g.slug = 'comedy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'absurdity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'meaning-of-life'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'bureaucracy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'space'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'humor'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'comedy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'satirical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'space'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W' AND t.slug = 'iconic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370778W', 'https://openlibrary.org/works/OL15370778W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370778W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370778W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Foundation by Isaac Asimov
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Foundation', 'Isaac Asimov', 'Mathematician Hari Seldon develops psychohistory — a science that can predict the future of large populations — and discovers that the Galactic Empire will collapse, leading to 30,000 years of dark ages. He creates the Foundation, a colony of scientists on the edge of the galaxy, to preserve knowledge and shorten the dark ages to 1,000 years. The novel spans centuries, with each section following a different generation of Foundation leaders as they navigate crises predicted by Seldon''s plan. Asimov''s prose is clear and intellectual, with a focus on ideas over characters. Themes include the predictability of history, the role of science in society, the tension between determinism and free will, and the manipulation of populations. The pacing is episodic, with each section building to a crisis and resolution.', 'open_library', 'OL15370779W', 'https://covers.openlibrary.org/b/id/8234480-L.jpg', 'Thoughtful', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'history'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'science'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'determinism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'civilization'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'power'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'hard-sci-fi'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'epic-scale'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'galactic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370779W', 'https://openlibrary.org/works/OL15370779W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370779W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370779W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- I, Robot by Isaac Asimov
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('I, Robot', 'Isaac Asimov', 'A collection of interconnected short stories about robots and their interactions with humans, framed by an interview with Dr. Susan Calvin, a robopsychologist. The stories explore the Three Laws of Robotics and their unintended consequences. Asimov''s prose is clear and logical, with a focus on ideas and puzzles. The stories range from humorous to philosophical, exploring themes of consciousness, ethics, the relationship between humans and machines, and the limits of logic. The Three Laws — (1) a robot may not injure a human, (2) a robot must obey orders, (3) a robot must protect its own existence — create a framework for exploring moral dilemmas. The pacing varies by story, with some being fast-paced puzzles and others more contemplative.', 'open_library', 'OL15370780W', 'https://covers.openlibrary.org/b/id/8234481-L.jpg', 'Thoughtful', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'robotics'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'ethics'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'consciousness'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'technology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'logic'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'short-stories'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'robots'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370780W', 'https://openlibrary.org/works/OL15370780W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370780W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370780W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Three-Body Problem by Cixin Liu
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Three-Body Problem', 'Cixin Liu', 'During China''s Cultural Revolution, a secret military project sends signals into space. An alien civilization on the brink of destruction receives the signal and begins its journey to Earth. The novel alternates between the Cultural Revolution era and the present day, where a nanophysicist investigates a series of scientist suicides and discovers a virtual reality game called Three Body. Liu''s prose is dense and scientific, with a focus on physics, astronomy, and the philosophy of science. The novel is a thought experiment in first contact, exploring the Fermi paradox, the dark forest hypothesis, and the question of whether humanity is ready for contact with a superior civilization. Themes include first contact, science, political trauma, and the nature of civilization. The pacing is deliberate with bursts of revelation.', 'open_library', 'OL15370781W', 'https://covers.openlibrary.org/b/id/8234482-L.jpg', 'Thoughtful', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND g.slug = 'hard-science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'first-contact'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'science'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'political-trauma'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'civilization'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'physics'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'hard-sci-fi'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'chinese'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'first-contact'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370781W', 'https://openlibrary.org/works/OL15370781W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370781W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370781W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Dark Forest by Cixin Liu
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Dark Forest', 'Cixin Liu', 'The sequel to The Three-Body Problem. Humanity faces the Trisolaran fleet, which will arrive in 400 years. The UN creates the Wallfacer Project, designating four individuals as Wallfacers who must develop defense strategies in their minds, where the Trisolarans cannot read them. The novel follows Luo Ji, a sociologist who discovers the Dark Forest theory — the universe is a dark forest where civilizations hide from each other, and any civilization that reveals itself is destroyed. Liu''s prose is even more philosophical than the first book, with extended explorations of game theory, deterrence, and the ethics of survival. Themes include deterrence, the dark forest hypothesis, sacrifice, and the ethics of survival. The pacing is slow and intellectual, building to a stunning revelation.', 'open_library', 'OL15370782W', 'https://covers.openlibrary.org/b/id/8234483-L.jpg', 'Thoughtful', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND g.slug = 'hard-science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'deterrence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'survival'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'game-theory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'first-contact'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'sequel'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'hard-sci-fi'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'chinese'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370782W', 'https://openlibrary.org/works/OL15370782W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370782W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370782W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Death's End by Cixin Liu
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Death''s End', 'Cixin Liu', 'The final book in the Remembrance of Earth''s Past trilogy. The novel spans centuries, following Cheng Xin, an aerospace engineer who becomes the Swordholder — the person responsible for triggering a dark forest deterrent. The novel explores the ultimate consequences of the dark forest theory, including the collapse of the solar system and humanity''s desperate attempt to survive in the universe. Liu''s prose is at its most ambitious, with cosmic-scale concepts and a non-linear timeline. Themes include sacrifice, the dark forest, the nature of the universe, survival, and the limits of human understanding. The pacing is epic, spanning millennia with a focus on large-scale ideas. Content warnings: cosmic-scale destruction, suicide.', 'open_library', 'OL15370783W', 'https://covers.openlibrary.org/b/id/8234484-L.jpg', 'Dark', 'Moderate', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND g.slug = 'hard-science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'cosmic-scale'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'dark-forest'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'survival'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'universe'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'finale'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'hard-sci-fi'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'chinese'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W' AND t.slug = 'cosmic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370783W', 'https://openlibrary.org/works/OL15370783W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370783W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370783W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Master and Margarita by Mikhail Bulgakov
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Master and Margarita', 'Mikhail Bulgakov', 'The Devil, disguised as Professor Woland, arrives in 1930s Moscow with his entourage (including a talking cat named Behemoth and a naked witch) to wreak havoc on the city''s corrupt literary establishment. Meanwhile, the Master, a writer, has written a novel about Pontius Pilate and Yeshua Ha-Notsri (Jesus), and Margarita, his lover, makes a deal with the Devil to save him. Bulgakov''s prose is satirical, fantastical, and deeply philosophical. The novel is a masterpiece of magical realism, weaving together the Moscow satire and the biblical Pilate narrative. Themes include good vs. evil, the nature of truth, the power of art, Soviet corruption, and the question of what is real. The pacing is episodic, alternating between the two narratives.', 'open_library', 'OL15370784W', 'https://covers.openlibrary.org/b/id/8234485-L.jpg', 'Witty', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND g.slug = 'magical-realism'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND g.slug = 'satire'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'truth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'art'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'corruption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'satan'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'russian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'satirical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'magical-realism'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370784W', 'https://openlibrary.org/works/OL15370784W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370784W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370784W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Crime and Punishment by Fyodor Dostoevsky
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Crime and Punishment', 'Fyodor Dostoevsky', 'Raskolnikov, a poor ex-student in St. Petersburg, murders an old pawnbroker and her sister, believing himself to be a ''superman'' above moral law. The novel follows his psychological torment after the crime — guilt, paranoia, and the slow unraveling of his rationalizations. Dostoevsky''s prose is intense, psychological, and philosophical, with extended internal monologues. The novel is a exploration of morality, guilt, redemption, and the psychology of crime. Themes include guilt, redemption, morality, poverty, and the nature of evil. The pacing is deliberate, with a focus on psychological depth over plot. The novel''s exploration of Raskolnikov''s mind is one of the greatest achievements in literature.', 'open_library', 'OL15370785W', 'https://covers.openlibrary.org/b/id/8234486-L.jpg', 'Dark', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND g.slug = 'psychological-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'guilt'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'morality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'poverty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'psychology'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'russian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'psychological'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W' AND t.slug = 'crime'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370785W', 'https://openlibrary.org/works/OL15370785W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370785W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370785W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Brothers Karamazov by Fyodor Dostoevsky
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Brothers Karamazov', 'Fyodor Dostoevsky', 'Three brothers — Dmitri (the sensualist), Ivan (the intellectual), and Alyosha (the spiritual) — are caught in a family drama involving their father''s murder. The novel is a philosophical exploration of faith, doubt, free will, and the nature of evil. Dostoevsky''s prose is dense and philosophical, with extended debates (notably the Grand Inquisitor chapter) that explore the tension between faith and reason. The novel is considered one of the greatest works of world literature. Themes include faith vs. doubt, free will, evil, redemption, and the nature of God. The pacing is slow and deliberate, with a focus on ideas and character psychology.', 'open_library', 'OL15370786W', 'https://covers.openlibrary.org/b/id/8234487-L.jpg', 'Dark', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND g.slug = 'philosophical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'faith'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'doubt'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'free-will'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'russian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'family-drama'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370786W', 'https://openlibrary.org/works/OL15370786W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370786W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370786W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Anna Karenina by Leo Tolstoy
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Anna Karenina', 'Leo Tolstoy', 'Anna Karenina, a married aristocrat in Imperial Russia, begins an affair with Count Vronsky. As the affair deepens, Anna''s social standing collapses, and she is ostracized by Russian society. Parallel to Anna''s story is the story of Levin, a landowner who seeks meaning in rural life and his love for Kitty. Tolstoy''s prose is masterful, with a psychological depth and social observation that is unparalleled. The novel is a meditation on love, marriage, family, and the search for meaning. Themes include love, marriage, social convention, the search for meaning, and the contrast between urban and rural life. The pacing is deliberate and expansive, with a focus on character and society.', 'open_library', 'OL15370787W', 'https://covers.openlibrary.org/b/id/8234488-L.jpg', 'Thoughtful', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'marriage'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'social-convention'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'meaning'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'family'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'russian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370787W', 'https://openlibrary.org/works/OL15370787W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370787W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370787W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- War and Peace by Leo Tolstoy
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('War and Peace', 'Leo Tolstoy', 'The epic story of Russian society during the Napoleonic Wars, following five aristocratic families — the Bezukhovs, the Bolkonskys, the Rostovs, the Kuragins, and the Drubetskoys. The novel weaves together personal dramas (love, marriage, betrayal, growth) with the grand sweep of history (the Battle of Austerlitz, the burning of Moscow, the French retreat). Tolstoy''s prose is monumental, with a narrative voice that shifts between intimate character study and philosophical essay. The novel is considered one of the greatest works of world literature. Themes include history, free will, war, love, family, and the search for meaning. The pacing is vast and episodic, spanning years with a focus on character development and historical reflection.', 'open_library', 'OL15370788W', 'https://covers.openlibrary.org/b/id/8234489-L.jpg', 'Thoughtful', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'history'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'free-will'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'war'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'family'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'russian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'historical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W' AND t.slug = 'award-winning'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370788W', 'https://openlibrary.org/works/OL15370788W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370788W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370788W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Pride and Prejudice by Jane Austen
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Pride and Prejudice', 'Jane Austen', 'Elizabeth Bennet, one of five daughters in a family of modest means, navigates the social world of Regency England. When the wealthy and proud Mr. Darcy enters her life, their initial dislike (fueled by pride and prejudice) slowly transforms into mutual respect and love. Austen''s prose is witty, precise, and socially observant, with a narrative voice that is both romantic and satirical. The novel is a comedy of manners that critiques the marriage market and class system of Regency England. Themes include pride, prejudice, marriage, class, and the tension between reason and emotion. The pacing is brisk and dialogue-driven, with a focus on social interaction and character revelation.', 'open_library', 'OL15370789W', 'https://covers.openlibrary.org/b/id/8234490-L.jpg', 'Witty', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'pride'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'prejudice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'marriage'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'class'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'regency'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'witty'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370789W', 'https://openlibrary.org/works/OL15370789W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370789W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370789W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Jane Eyre by Charlotte Brontë
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Jane Eyre', 'Charlotte Brontë', 'Jane Eyre, an orphan raised by cruel relatives, becomes a governess at Thornfield Hall, where she falls in love with the brooding Mr. Rochester. When a dark secret about Rochester''s past is revealed, Jane must choose between love and her own moral principles. Brontë''s prose is passionate and intense, with a first-person voice that conveys Jane''s inner strength and moral conviction. The novel is a Gothic romance that also explores themes of independence, morality, social class, and the search for belonging. Themes include independence, morality, love, social class, and the search for home. The pacing is deliberate, building to a dramatic revelation and a satisfying conclusion.', 'open_library', 'OL15370790W', 'https://covers.openlibrary.org/b/id/8234491-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'independence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'morality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'social-class'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'home'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'female-protagonist'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370790W', 'https://openlibrary.org/works/OL15370790W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370790W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370790W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Wuthering Heights by Emily Brontë
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Wuthering Heights', 'Emily Brontë', 'The passionate, destructive love between Heathcliff and Catherine Earnshaw on the Yorkshire moors. After Catherine marries the wealthy Edgar Linton, Heathcliff disappears and returns years later, wealthy and bent on revenge. The novel is told through multiple narrators, with a nonlinear structure that mirrors the cyclical nature of the story. Brontë''s prose is wild, passionate, and elemental, with a Gothic atmosphere that pervades every page. Themes include destructive love, revenge, social class, the natural world, and the persistence of passion beyond death. The pacing is intense and relentless, with a focus on emotional extremes. The novel is a masterpiece of Gothic literature.', 'open_library', 'OL15370791W', 'https://covers.openlibrary.org/b/id/8234492-L.jpg', 'Dark', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'revenge'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'social-class'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'obsession'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'dark'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370791W', 'https://openlibrary.org/works/OL15370791W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370791W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370791W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Frankenstein by Mary Shelley
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Frankenstein', 'Mary Shelley', 'Victor Frankenstein, a young scientist, creates a living being from dead body parts. Horrified by his creation, he abandons it. The creature, intelligent but rejected by society, seeks revenge on its creator. The novel is told through multiple narrators — Captain Walton, Victor, and the creature — with a nested structure. Shelley''s prose is Gothic and philosophical, exploring the consequences of unchecked ambition. The novel is considered the first science fiction novel. Themes include creation, responsibility, isolation, the dangers of science, and the nature of monstrosity. The pacing is deliberate, building to a tragic climax. The novel raises questions about the ethics of scientific experimentation and the responsibility of creators.', 'open_library', 'OL15370792W', 'https://covers.openlibrary.org/b/id/8234493-L.jpg', 'Dark', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND g.slug = 'science-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND g.slug = 'horror'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'creation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'responsibility'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'isolation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'science'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'monstrosity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'science-fiction'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'horror'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370792W', 'https://openlibrary.org/works/OL15370792W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370792W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370792W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Dracula by Bram Stoker
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Dracula', 'Bram Stoker', 'Count Dracula, a vampire from Transylvania, moves to England to spread his curse. A group of friends — including Jonathan Harker, Mina Murray, and Professor Van Helsing — must stop him. The novel is told through diary entries, letters, and newspaper clippings, creating a documentary feel. Stoker''s prose is Gothic and atmospheric, with a focus on dread and the supernatural. The novel established many of the conventions of vampire fiction. Themes include the fear of the foreign, sexuality, religion, science vs. superstition, and the threat to Victorian society. The pacing is slow and atmospheric, building to a climactic chase. The novel is a foundational work of horror literature.', 'open_library', 'OL15370793W', 'https://covers.openlibrary.org/b/id/8234494-L.jpg', 'Dark', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND g.slug = 'horror'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'fear-of-the-foreign'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'sexuality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'religion'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'science-vs-superstition'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'horror'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'vampire'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W' AND t.slug = 'epistolary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370793W', 'https://openlibrary.org/works/OL15370793W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370793W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370793W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Picture of Dorian Gray by Oscar Wilde
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Picture of Dorian Gray', 'Oscar Wilde', 'Dorian Gray, a young and beautiful man, wishes that his portrait would age instead of him. His wish is granted, and Dorian remains young while the portrait ages and reflects his moral decay. Wilde''s prose is witty, elegant, and decadent, with a focus on aestheticism and the relationship between art and life. The novel is a Gothic horror story wrapped in a philosophical meditation on beauty, morality, and the consequences of hedonism. Themes include beauty, morality, hedonism, art vs. life, and the corruption of the soul. The pacing is deliberate, with a focus on dialogue and philosophical discussion. The novel is a masterpiece of Victorian Gothic literature.', 'open_library', 'OL15370794W', 'https://covers.openlibrary.org/b/id/8234495-L.jpg', 'Dark', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND g.slug = 'horror'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'beauty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'morality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'hedonism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'art-vs-life'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'corruption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'aestheticism'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370794W', 'https://openlibrary.org/works/OL15370794W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370794W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370794W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Strange Case of Dr. Jekyll and Mr. Hyde by Robert Louis Stevenson
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Strange Case of Dr. Jekyll and Mr. Hyde', 'Robert Louis Stevenson', 'Dr. Jekyll, a respected scientist, creates a potion that transforms him into Mr. Hyde, a violent and amoral alter ego. The novel explores the duality of human nature — the struggle between good and evil within a single person. Stevenson''s prose is tense and atmospheric, with a focus on mystery and suspense. The novel is a Gothic thriller that also explores themes of identity, repression, and the nature of evil. Themes include duality, identity, repression, evil, and the nature of humanity. The pacing is fast and suspenseful, building to a dramatic revelation. The novel is a classic of Victorian Gothic literature and has become a cultural touchstone.', 'open_library', 'OL15370795W', 'https://covers.openlibrary.org/b/id/8234496-L.jpg', 'Dark', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND g.slug = 'horror'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND g.slug = 'thriller'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'duality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'identity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'repression'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'human-nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'thriller'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W' AND t.slug = 'psychological'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370795W', 'https://openlibrary.org/works/OL15370795W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370795W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370795W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Adventures of Sherlock Holmes by Arthur Conan Doyle
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Adventures of Sherlock Holmes', 'Arthur Conan Doyle', 'A collection of twelve short stories featuring Sherlock Holmes and Dr. Watson. The stories showcase Holmes''s deductive reasoning, his knowledge of forensic science, and his unconventional methods. Doyle''s prose is clear and engaging, with a focus on plot and character. The stories range from mysteries of murder and theft to cases of missing persons and blackmail. Themes include justice, deduction, friendship, and the power of observation. The pacing is brisk, with each story building to a revelation. Holmes is the archetype of the brilliant detective, and Watson is the perfect narrator — loyal, observant, and slightly in awe of his friend.', 'open_library', 'OL15370796W', 'https://covers.openlibrary.org/b/id/8234497-L.jpg', 'Witty', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND g.slug = 'detective-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'deduction'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'friendship'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'observation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'crime'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'detective'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'short-stories'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370796W', 'https://openlibrary.org/works/OL15370796W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370796W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370796W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Hound of the Baskervilles by Arthur Conan Doyle
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Hound of the Baskervilles', 'Arthur Conan Doyle', 'Sherlock Holmes and Dr. Watson investigate the legend of a supernatural hound that haunts the Baskerville family on the moors of Devonshire. The novel is a Gothic mystery that blends detective fiction with horror. Doyle''s prose is atmospheric and suspenseful, with a focus on the eerie Dartmoor setting. The novel is the most famous Sherlock Holmes story and a masterpiece of the detective genre. Themes include superstition vs. reason, fear, inheritance, and the power of legend. The pacing is deliberate, building to a dramatic climax. The novel''s Gothic atmosphere sets it apart from the other Holmes stories.', 'open_library', 'OL15370797W', 'https://covers.openlibrary.org/b/id/8234498-L.jpg', 'Dark', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND g.slug = 'mystery'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'superstition'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'fear'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'inheritance'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'legend'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'reason'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'mystery'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'detective'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W' AND t.slug = 'hound'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370797W', 'https://openlibrary.org/works/OL15370797W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370797W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370797W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Three Musketeers by Alexandre Dumas
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Three Musketeers', 'Alexandre Dumas', 'D''Artagnan, a young Gascon, travels to Paris to join the King''s Musketeers. He befriends Athos, Porthos, and Aramis, and they become embroiled in political intrigue involving the Queen, the Duke of Buckingham, and the villainous Cardinal Richelieu. Dumas''s prose is swashbuckling and entertaining, with a focus on adventure and camaraderie. The novel is a classic of adventure literature. Themes include friendship, honor, loyalty, political intrigue, and the romance of adventure. The pacing is fast and action-packed, with duels, chases, and escapes. The novel''s famous motto — ''All for one and one for all'' — captures its spirit of brotherhood.', 'open_library', 'OL15370798W', 'https://covers.openlibrary.org/b/id/8234499-L.jpg', 'Witty', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'friendship'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'honor'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'loyalty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'adventure'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'political-intrigue'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'adventure'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'swashbuckling'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'french'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W' AND t.slug = 'brotherhood'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370798W', 'https://openlibrary.org/works/OL15370798W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370798W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370798W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Count of Monte Cristo by Alexandre Dumas
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Count of Monte Cristo', 'Alexandre Dumas', 'Edmond Dantès, a young sailor, is falsely imprisoned on the day of his wedding. After 14 years in prison, he escapes, discovers a hidden treasure, and returns to Paris as the mysterious Count of Monte Cristo to exact revenge on those who betrayed him. Dumas''s prose is grand and dramatic, with a complex plot of revenge, redemption, and justice. The novel is a masterpiece of adventure literature. Themes include revenge, justice, redemption, betrayal, and the corrupting influence of wealth. The pacing is deliberate, with a slow build to a series of dramatic confrontations. The novel''s exploration of the ethics of revenge is one of its most enduring qualities.', 'open_library', 'OL15370799W', 'https://covers.openlibrary.org/b/id/8234500-L.jpg', 'Dark', 'Moderate', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'revenge'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'betrayal'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'wealth'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'adventure'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'revenge'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'french'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370799W', 'https://openlibrary.org/works/OL15370799W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370799W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370799W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Les Misérables by Victor Hugo
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Les Misérables', 'Victor Hugo', 'Jean Valjean, a former convict, seeks redemption after being shown mercy by a bishop. He becomes a successful businessman and mayor, but is pursued by the relentless Inspector Javert. The novel interweaves Valjean''s story with the lives of other characters — Fantine, Cosette, Marius, and the revolutionary students of 1832 Paris. Hugo''s prose is expansive and passionate, with extended digressions on history, philosophy, and social issues. The novel is a masterpiece of 19th-century literature. Themes include redemption, justice, poverty, revolution, and the power of love. The pacing is epic, spanning decades with a focus on character and social commentary.', 'open_library', 'OL15370800W', 'https://covers.openlibrary.org/b/id/8234501-L.jpg', 'Warm', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'poverty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'revolution'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'french'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W' AND t.slug = 'historical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370800W', 'https://openlibrary.org/works/OL15370800W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370800W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370800W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Phantom of the Opera by Gaston Leroux
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Phantom of the Opera', 'Gaston Leroux', 'Christine Daaé, a young singer at the Paris Opera, is mentored by a mysterious figure who lives in the catacombs beneath the opera house. The Phantom, a deformed genius, becomes obsessed with Christine and demands she choose him over her lover Raoul. Leroux''s prose is Gothic and melodramatic, with a focus on atmosphere and suspense. The novel is a Gothic romance that also explores themes of beauty, obsession, art, and the relationship between creator and creation. Themes include obsession, beauty, art, isolation, and the nature of genius. The pacing is deliberate, building to a dramatic climax.', 'open_library', 'OL15370801W', 'https://covers.openlibrary.org/b/id/8234502-L.jpg', 'Dark', 'Moderate', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND g.slug = 'gothic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND g.slug = 'romance'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'obsession'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'beauty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'art'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'isolation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'genius'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'gothic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'french'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'romance'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W' AND t.slug = 'opera'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370801W', 'https://openlibrary.org/works/OL15370801W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370801W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370801W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Don Quixote by Miguel de Cervantes
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Don Quixote', 'Miguel de Cervantes', 'Don Quixote, an aging nobleman obsessed with chivalric romances, sets out on a quest to revive knight-errantry. Accompanied by his squire Sancho Panza, he tilts at windmills, frees prisoners, and pursues his idealized lady Dulcinea. Cervantes''s prose is witty, metafictional, and deeply human. The novel is considered the first modern novel and a foundational work of Western literature. Themes include idealism vs. reality, madness, the power of imagination, the nature of fiction, and the relationship between art and life. The pacing is episodic, with a series of adventures that build to a poignant conclusion. The novel is both a comedy and a tragedy.', 'open_library', 'OL15370802W', 'https://covers.openlibrary.org/b/id/8234503-L.jpg', 'Witty', 'Moderate', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND g.slug = 'satire'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'idealism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'reality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'madness'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'imagination'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'art-vs-life'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'spanish'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'satirical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'metafiction'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370802W', 'https://openlibrary.org/works/OL15370802W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370802W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370802W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Divine Comedy by Dante Alighieri
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Divine Comedy', 'Dante Alighieri', 'Dante, guided by the poet Virgil and then by Beatrice, journeys through Hell, Purgatory, and Paradise. The poem is an allegorical journey of the soul toward God, with detailed descriptions of each realm and its inhabitants. Dante''s verse is masterful, with a terza rima structure that mirrors the journey. The poem is a cornerstone of Western literature and a masterpiece of medieval thought. Themes include sin, redemption, justice, divine love, and the nature of the cosmos. The pacing is deliberate, with each canto advancing the journey and revealing new theological insights. The poem is both a personal spiritual journey and a universal statement about the human condition.', 'open_library', 'OL15370803W', 'https://covers.openlibrary.org/b/id/8234504-L.jpg', 'Epic', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND g.slug = 'poetry'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND g.slug = 'fantasy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'sin'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'divine-love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'cosmos'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'italian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'poetry'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'allegory'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370803W', 'https://openlibrary.org/works/OL15370803W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370803W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370803W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Iliad by Homer
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Iliad', 'Homer', 'The epic poem of the Trojan War, focusing on the wrath of Achilles. The poem covers a few weeks in the final year of the ten-year siege, with extended flashbacks and digressions. Homer''s verse is powerful and direct, with a focus on heroic action and emotional intensity. The poem is a foundational work of Western literature. Themes include glory, honor, wrath, mortality, and the cost of war. The pacing is intense and relentless, with a focus on battle and emotional confrontation. The poem explores the nature of heroism and the human cost of war.', 'open_library', 'OL15370804W', 'https://covers.openlibrary.org/b/id/8234505-L.jpg', 'Epic', 'Fast', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND g.slug = 'poetry'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND g.slug = 'mythology'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'glory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'honor'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'wrath'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'mortality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'war'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'greek'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'poetry'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'mythology'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370804W', 'https://openlibrary.org/works/OL15370804W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370804W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370804W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Odyssey by Homer
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Odyssey', 'Homer', 'The epic poem of Odysseus''s ten-year journey home from the Trojan War. Facing monsters, gods, and temptations, Odysseus must use his cunning and determination to return to Ithaca and reclaim his kingdom. Homer''s verse is adventurous and imaginative, with a focus on storytelling and wonder. The poem is a foundational work of Western literature. Themes include homecoming, cunning, loyalty, temptation, and the journey. The pacing is episodic, with each book presenting a new adventure. The poem explores the nature of heroism, the importance of home, and the power of storytelling.', 'open_library', 'OL15370805W', 'https://covers.openlibrary.org/b/id/8234506-L.jpg', 'Epic', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND g.slug = 'poetry'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND g.slug = 'mythology'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'homecoming'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'cunning'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'loyalty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'temptation'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'journey'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'greek'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'poetry'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'mythology'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370805W', 'https://openlibrary.org/works/OL15370805W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370805W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370805W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- A Tale of Two Cities by Charles Dickens
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('A Tale of Two Cities', 'Charles Dickens', 'Set in London and Paris during the French Revolution, the novel follows the lives of Dr. Manette, his daughter Lucie, and Charles Darnay, a French aristocrat. The story is one of sacrifice, redemption, and the power of love in the face of revolutionary violence. Dickens''s prose is dramatic and passionate, with a focus on social justice and human dignity. The novel''s opening line — ''It was the best of times, it was the worst of times'' — is one of the most famous in literature. Themes include sacrifice, redemption, revolution, love, and the duality of human nature. The pacing is deliberate, building to a dramatic climax.', 'open_library', 'OL15370806W', 'https://covers.openlibrary.org/b/id/8234507-L.jpg', 'Dark', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'sacrifice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'revolution'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'duality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'french-revolution'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'historical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'dramatic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W' AND t.slug = 'english'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370806W', 'https://openlibrary.org/works/OL15370806W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370806W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370806W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Great Expectations by Charles Dickens
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Great Expectations', 'Charles Dickens', 'Pip, a poor orphan, is given a fortune by an anonymous benefactor and rises to the rank of gentleman. The novel follows his moral and social development as he navigates love, friendship, and the consequences of his ambitions. Dickens''s prose is rich and detailed, with a focus on character and social observation. The novel is a bildungsroman that explores themes of social class, ambition, love, guilt, and the nature of true gentility. The pacing is deliberate, with a focus on character development and social commentary. The novel''s memorable characters — Miss Havisham, Estella, Magwitch — are among the most iconic in literature.', 'open_library', 'OL15370807W', 'https://covers.openlibrary.org/b/id/8234508-L.jpg', 'Warm', 'Moderate', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND g.slug = 'coming-of-age'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'social-class'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'ambition'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'love'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'guilt'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'coming-of-age'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'bildungsroman'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'english'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370807W', 'https://openlibrary.org/works/OL15370807W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370807W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370807W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Oliver Twist by Charles Dickens
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Oliver Twist', 'Charles Dickens', 'Oliver Twist, an orphan in Victorian London, is born in a workhouse and endures a series of hardships before finding a home with the benevolent Mr. Brownlow. The novel follows Oliver through the criminal underworld of London, where he encounters Fagin, the Artful Dodger, and the brutal Bill Sikes. Dickens''s prose is vivid and passionate, with a focus on social reform. The novel is a powerful indictment of Victorian poverty and the treatment of children. Themes include poverty, crime, innocence, social reform, and the nature of good and evil. The pacing is brisk, with a focus on plot and adventure.', 'open_library', 'OL15370808W', 'https://covers.openlibrary.org/b/id/8234509-L.jpg', 'Dark', 'Fast', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'poverty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'crime'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'innocence'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'social-reform'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'good-vs-evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'victorian'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'social-commentary'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'orphan'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W' AND t.slug = 'english'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370808W', 'https://openlibrary.org/works/OL15370808W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370808W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370808W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Moby-Dick by Herman Melville
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Moby-Dick', 'Herman Melville', 'Ishmael, a sailor, joins the crew of the Pequod, a whaling ship commanded by Captain Ahab, who is obsessed with killing the white whale Moby Dick that took his leg. The novel is a vast, encyclopedic exploration of whaling, philosophy, and the human condition. Melville''s prose is epic and Shakespearean, with extended digressions on cetology, philosophy, and the nature of evil. The novel is a masterpiece of American literature. Themes include obsession, the nature of evil, the relationship between man and nature, fate, and the limits of knowledge. The pacing is slow and deliberate, with a focus on atmosphere and ideas.', 'open_library', 'OL15370809W', 'https://covers.openlibrary.org/b/id/8234510-L.jpg', 'Dark', 'Slow', 'Epic')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND g.slug = 'adventure'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'obsession'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'fate'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'evil'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'knowledge'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'whaling'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W' AND t.slug = 'epic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370809W', 'https://openlibrary.org/works/OL15370809W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370809W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370809W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Scarlet Letter by Nathaniel Hawthorne
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Scarlet Letter', 'Nathaniel Hawthorne', 'Hester Prynne, a woman in Puritan New England, is forced to wear a scarlet letter ''A'' for adultery. The novel explores the consequences of sin, guilt, and hypocrisy in a rigid religious society. Hawthorne''s prose is rich and symbolic, with a focus on moral and psychological complexity. The novel is a meditation on sin, guilt, redemption, and the nature of evil. Themes include sin, guilt, redemption, hypocrisy, and the relationship between the individual and society. The pacing is deliberate, with a focus on character and symbolism. The novel is a cornerstone of American literature.', 'open_library', 'OL15370810W', 'https://covers.openlibrary.org/b/id/8234511-L.jpg', 'Dark', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND g.slug = 'literary-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND g.slug = 'historical-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'sin'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'guilt'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'redemption'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'hypocrisy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'society'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'puritan'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'symbolic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W' AND t.slug = 'historical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370810W', 'https://openlibrary.org/works/OL15370810W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370810W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370810W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Walden by Henry David Thoreau
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Walden', 'Henry David Thoreau', 'Thoreau''s account of his two years living in a cabin near Walden Pond. The book is a meditation on simple living, self-reliance, and the relationship between humans and nature. Thoreau''s prose is precise, observant, and philosophical, with a focus on the details of daily life and the natural world. The book is a foundational work of American transcendentalism. Themes include simplicity, self-reliance, nature, individuality, and the critique of modern society. The pacing is contemplative, with a focus on observation and reflection. The book is both a personal narrative and a philosophical treatise.', 'open_library', 'OL15370811W', 'https://covers.openlibrary.org/b/id/8234512-L.jpg', 'Thoughtful', 'Slow', 'Medium')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND g.slug = 'non-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND g.slug = 'philosophy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'simplicity'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'self-reliance'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'nature'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'individuality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'society'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'american'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'transcendentalism'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'nature'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W' AND t.slug = 'philosophical'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370811W', 'https://openlibrary.org/works/OL15370811W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370811W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370811W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Republic by Plato
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Republic', 'Plato', 'Plato''s dialogue on justice, the ideal state, and the philosopher-king. The dialogue explores the nature of justice, the structure of the ideal city, and the role of education and philosophy in governance. Plato''s prose is dialectical and philosophical, with a focus on argument and reasoning. The book is a foundational work of Western philosophy. Themes include justice, governance, education, philosophy, and the nature of reality. The pacing is deliberate, with extended dialogues and philosophical arguments. The book''s allegory of the cave is one of the most famous images in philosophy.', 'open_library', 'OL15370812W', 'https://covers.openlibrary.org/b/id/8234513-L.jpg', 'Thoughtful', 'Slow', 'Long')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND g.slug = 'philosophy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'justice'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'governance'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'education'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'philosophy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'reality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'greek'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'philosophy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'political'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W' AND t.slug = 'foundational'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370812W', 'https://openlibrary.org/works/OL15370812W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370812W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370812W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- Meditations by Marcus Aurelius
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('Meditations', 'Marcus Aurelius', 'The personal writings of the Roman Emperor Marcus Aurelius, reflecting on Stoic philosophy, duty, and the nature of life. The meditations are a series of notes to himself, written during his military campaigns. Aurelius''s prose is spare, direct, and profound, with a focus on self-discipline and acceptance. The book is a foundational work of Stoic philosophy. Themes include duty, acceptance, mortality, self-discipline, and the nature of the cosmos. The pacing is aphoristic, with short reflections that build to a comprehensive philosophy of life. The book''s enduring appeal lies in its practical wisdom and its author''s humanity.', 'open_library', 'OL15370813W', 'https://covers.openlibrary.org/b/id/8234514-L.jpg', 'Thoughtful', 'Slow', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND g.slug = 'philosophy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND g.slug = 'classic'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND g.slug = 'non-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'duty'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'acceptance'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'mortality'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'self-discipline'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'stoicism'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'stoicism'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'roman'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'philosophy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W' AND t.slug = 'self-help'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370813W', 'https://openlibrary.org/works/OL15370813W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370813W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370813W'
ON CONFLICT (seed_work_id) DO NOTHING;

-- The Art of War by Sun Tzu
INSERT INTO public.books (title, author, description, source, external_id, cover_url, tone, pacing, length_category)
VALUES ('The Art of War', 'Sun Tzu', 'An ancient Chinese military treatise on strategy, tactics, and the philosophy of warfare. The text is a series of aphorisms and principles for winning conflicts without fighting. Sun Tzu''s prose is terse and aphoristic, with a focus on strategy and wisdom. The book has influenced military leaders, business strategists, and philosophers for centuries. Themes include strategy, deception, leadership, conflict, and the art of winning without fighting. The pacing is aphoristic, with short, punchy principles. The book''s enduring relevance lies in its universal application to competition, leadership, and conflict resolution.', 'open_library', 'OL15370814W', 'https://covers.openlibrary.org/b/id/8234515-L.jpg', 'Thoughtful', 'Fast', 'Short')
ON CONFLICT (source, external_id) DO NOTHING;

INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND g.slug = 'philosophy'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND g.slug = 'non-fiction'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_genres (book_id, genre_id)
SELECT b.id, g.id FROM public.books b CROSS JOIN public.genres g
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND g.slug = 'military'
ON CONFLICT (book_id, genre_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'strategy'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'leadership'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'conflict'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'deception'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_themes (book_id, theme_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.themes t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'victory'
ON CONFLICT (book_id, theme_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'classic'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'chinese'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'military'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'strategy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_tags (book_id, tag_id)
SELECT b.id, t.id FROM public.books b CROSS JOIN public.tags t
WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W' AND t.slug = 'philosophy'
ON CONFLICT (book_id, tag_id) DO NOTHING;
INSERT INTO public.book_details (book_id, canonical_url, metadata_url, protagonist_gender,
protagonist_characteristics, power_system, publication_status, original_language, platform,
alternative_titles, seed_work_id, verification_status, confidence, verified_at)
SELECT b.id, 'https://openlibrary.org/works/OL15370814W', 'https://openlibrary.org/works/OL15370814W', NULL, NULL, NULL, NULL, NULL, NULL, '[]', 'OL15370814W', 'verified', 'high', NULL FROM public.books b WHERE b.source = 'open_library' AND b.external_id = 'OL15370814W'
ON CONFLICT (seed_work_id) DO NOTHING;

COMMIT;

-- ====================================================================
-- End of catalog seed expansion (read-only preparation)
-- ====================================================================
