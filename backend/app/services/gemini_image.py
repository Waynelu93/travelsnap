import os
import io
from typing import Optional, List, Union, Dict
from PIL import Image, ImageOps
from google import genai
from ..config import get_settings
from ..logging_config import get_logger

settings = get_settings()
logger = get_logger()


def fix_image_orientation(image: Image.Image) -> Image.Image:
    """
    Fix image orientation based on EXIF data
    This ensures images are displayed correctly regardless of how they were taken
    """
    try:
        # Use ImageOps.exif_transpose to handle EXIF orientation
        image = ImageOps.exif_transpose(image)
        logger.debug("Applied EXIF orientation correction")
    except Exception as e:
        logger.debug(f"No EXIF orientation data or error applying it: {str(e)}")
    return image


class GeminiImageService:
    """Service for Gemini 2.5 Flash Image generation (Nano Banana)"""
    
    def __init__(self):
        self.client = genai.Client(api_key=settings.google_ai_api_key)
        self.model = 'gemini-2.5-flash-image'
        logger.debug(f"GeminiImageService initialized with model: {self.model}")
    
    async def generate_travel_photo(
        self,
        user_photo_path: Union[str, List[str]],
        place_name: str,
        place_description: Optional[str] = None,
        place_photo_path: Optional[str] = None,
        keywords: Optional[Dict] = None,
        use_two_step: bool = True
    ) -> Optional[Image.Image]:
        """
        Generate AI travel photo using one-step or two-step process
        
        Args:
            user_photo_path: Path(s) to user's photo(s). Can be single path or list of paths for photo sets
            place_name: Name of the travel destination
            place_description: Optional description of the place
            place_photo_path: Optional path to real place photo (for two-step generation)
            keywords: Optional dict with 'weather', 'mood', and 'outfit' keywords
            use_two_step: If True, use 2-step process (placeholder + face swap). If False, use 1-step (direct)
            
        Returns:
            PIL Image object of the generated photo, or None if generation fails
        """
        if use_two_step:
            # Two-step process: Generate placeholder then swap face
            return await self._generate_two_step(
                user_photo_path=user_photo_path,
                place_name=place_name,
                place_description=place_description,
                place_photo_path=place_photo_path,
                keywords=keywords
            )
        else:
            # One-step process: Direct generation
            return await self._generate_one_step(
                user_photo_path=user_photo_path,
                place_name=place_name,
                place_description=place_description,
                place_photo_path=place_photo_path,
                keywords=keywords
            )
    
    async def _generate_two_step(
        self,
        user_photo_path: Union[str, List[str]],
        place_name: str,
        place_description: Optional[str] = None,
        place_photo_path: Optional[str] = None,
        keywords: Optional[Dict] = None
    ) -> Optional[Image.Image]:
        """
        Two-step generation: Generate placeholder person at location, then swap face
        
        Args:
            user_photo_path: Path(s) to user's photo(s)
            place_name: Name of the travel destination
            place_description: Optional description of the place
            place_photo_path: Optional path to real place photo
            keywords: Optional keywords dict
            
        Returns:
            PIL Image object of the generated photo, or None if generation fails
        """
        try:
            logger.info(f"Starting two-step generation for place: {place_name}")
            
            # Validate that place photo is provided
            if not place_photo_path:
                logger.error("Place photo is required for two-step generation process")
                return None
            
            # Handle single photo or multiple photos
            if isinstance(user_photo_path, str):
                photo_paths = [user_photo_path]
            else:
                photo_paths = user_photo_path
            
            logger.debug(f"Number of user photos: {len(photo_paths)}")
            
            # STEP 1: Generate placeholder person at location
            placeholder_image = await self._generate_placeholder_person_at_location(
                place_photo_path=place_photo_path,
                place_name=place_name,
                place_description=place_description,
                keywords=keywords
            )
            
            if not placeholder_image:
                logger.error("Step 1 failed: Could not generate placeholder image")
                return None
            
            # STEP 2: Swap face with user's actual face
            final_image = await self._swap_face(
                placeholder_image=placeholder_image,
                user_photo_paths=photo_paths
            )
            
            if not final_image:
                logger.error("Step 2 failed: Could not swap face")
                return None
            
            logger.info(f"Two-step generation completed successfully: {final_image.size}")
            return final_image
            
        except Exception as e:
            logger.error(f"Error in two-step generation: {str(e)}", exc_info=True)
            return None
    
    async def _generate_one_step(
        self,
        user_photo_path: Union[str, List[str]],
        place_name: str,
        place_description: Optional[str] = None,
        place_photo_path: Optional[str] = None,
        keywords: Optional[Dict] = None
    ) -> Optional[Image.Image]:
        """
        One-step generation: Direct generation with person in scene
        
        Args:
            user_photo_path: Path(s) to user's photo(s)
            place_name: Name of the travel destination
            place_description: Optional description of the place
            place_photo_path: Optional path to real place photo
            keywords: Optional keywords dict
            
        Returns:
            PIL Image object of the generated photo, or None if generation fails
        """
        try:
            logger.info(f"Starting one-step generation for place: {place_name}")
            
            # Handle single photo or multiple photos
            if isinstance(user_photo_path, str):
                photo_paths = [user_photo_path]
            else:
                photo_paths = user_photo_path
            
            # Load user photos
            user_images = []
            for path in photo_paths:
                image = Image.open(path)
                image = fix_image_orientation(image)
                user_images.append(image)
                logger.debug(f"Loaded user image: {image.size}")
            
            # Build prompt for one-step generation
            is_multiple = len(user_images) > 1
            prompt = self._build_one_step_prompt(place_name, place_description, is_multiple, keywords)
            logger.debug(f"One-step prompt length: {len(prompt)}")
            
            # Prepare contents for API call
            contents = [prompt] + user_images
            
            # Add place photo if provided
            if place_photo_path:
                place_image = Image.open(place_photo_path)
                place_image = fix_image_orientation(place_image)
                contents.append(place_image)
                logger.info(f"Loaded place photo: {place_image.size}")
            
            # Call Gemini API
            logger.info("Calling Gemini API for one-step generation...")
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents
            )
            logger.debug("Received response from Gemini API")
            
            # Extract generated image
            image = self._extract_image_from_response(response)
            if image:
                logger.info(f"One-step generation completed successfully: {image.size}")
            else:
                logger.warning("One-step generation failed: No image in response")
            
            return image
            
        except Exception as e:
            logger.error(f"Error in one-step generation: {str(e)}", exc_info=True)
            return None
    
    def _build_one_step_prompt(
        self, 
        place_name: str, 
        place_description: Optional[str] = None,
        is_multiple: bool = False,
        keywords: Optional[Dict] = None
    ) -> str:
        """Build prompt for one-step direct generation"""
        # Build keywords description
        keywords_text = ""
        if keywords:
            keyword_parts = []
            if keywords.get('weather'):
                keyword_parts.append(f"Weather: {keywords['weather']}")
            if keywords.get('mood'):
                keyword_parts.append(f"Mood/Atmosphere: {keywords['mood']}")
            if keywords.get('outfit'):
                keyword_parts.append(f"Outfit/Clothing: {keywords['outfit']}")
            
            if keyword_parts:
                keywords_text = "\n\nADDITIONAL REQUIREMENTS:\n" + "\n".join(f"- {part}" for part in keyword_parts)
        
        reference_text = "the provided reference photos" if is_multiple else "the provided reference photo"
        place_photo_text = "Use the location photo as reference for the background and setting. " if place_description and "photo" in place_description.lower() else ""
        
        prompt = (
            f"Generate a realistic travel photography style photo showing the person from {reference_text} "
            f"at {place_name}. "
            f"{place_photo_text}"
            f"\n\n"
            f"REQUIREMENTS:\n"
            f"- The person in the photo must look exactly like the person in the reference photo(s)\n"
            f"- Include their face with accurate facial features (eyes, nose, mouth, face shape)\n"
            f"- Include their hairstyle, hair color, and hair length from the reference\n"
            f"- Position the person naturally within the scene at {place_name}\n"
            f"- Make it look like a genuine travel check-in photo\n"
            f"- The background should feature recognizable landmarks or scenery from {place_name}\n"
            f"- Use realistic lighting and atmosphere appropriate for the location\n"
            f"- The photo should look natural and authentic, as if taken by a tourist\n"
        )
        
        if is_multiple:
            prompt += (
                "\n"
                "MULTIPLE REFERENCE PHOTOS:\n"
                "You have been given MULTIPLE photos of the SAME person from different angles. "
                "Study ALL of them to understand this person's facial features and hairstyle accurately. "
                "The generated person must be recognizable as the same person from all reference angles.\n"
            )
        
        if place_description:
            prompt += f"\n\nLocation context: {place_description}"
        
        prompt += keywords_text
        
        return prompt
    
    def _build_placeholder_prompt(self, place_name: str, place_description: Optional[str] = None, keywords: Optional[Dict] = None) -> str:
        """Build prompt for generating placeholder person at location (Step 1)"""
        # Build keywords description
        keywords_text = ""
        if keywords:
            keyword_parts = []
            if keywords.get('weather'):
                keyword_parts.append(f"Weather: {keywords['weather']}")
            if keywords.get('mood'):
                keyword_parts.append(f"Mood/Atmosphere: {keywords['mood']}")
            if keywords.get('outfit'):
                keyword_parts.append(f"Outfit/Clothing: {keywords['outfit']}")
            
            if keyword_parts:
                keywords_text = "\n\nADDITIONAL REQUIREMENTS:\n" + "\n".join(f"- {part}" for part in keyword_parts)
        
        base_prompt = (
            f"Generate a realistic travel photography style photo at {place_name}. "
            f"Use the provided location photo as reference for the background and setting. "
            f"\n\n"
            f"REQUIREMENTS:\n"
            f"- Include a person in the photo with a placeholder/generic face (minimal facial detail)\n"
            f"- The person should be positioned naturally within the scene\n"
            f"- Match the lighting, atmosphere, and style of a genuine travel photo\n"
            f"- Keep the background and landmarks recognizable and authentic\n"
            f"- Make it look like a natural travel check-in photo\n"
        )
        
        if place_description:
            base_prompt += f"\nLocation context: {place_description}"
        
        base_prompt += keywords_text
        
        return base_prompt
    
    def _build_faceswap_prompt(self, is_multiple: bool = False) -> str:
        """Build prompt for face and hair swapping (Step 2) - focused on making it look like the reference person"""
        if is_multiple:
            prompt = (
                "FACE AND HAIR SWAP TASK:\n\n"
                "IMAGE ORDER:\n"
                "1. FIRST IMAGE: A scene photo with a placeholder person (TARGET scene/background to use)\n"
                "2-N. REFERENCE IMAGES: Multiple photos of the SAME real person (SOURCE for face and hair)\n\n"
                
                "PRIMARY OBJECTIVE:\n"
                "Replace the placeholder person's HEAD (face + hair) with the real person's HEAD from the reference images. "
                "The final result must look like the REAL PERSON standing in that scene.\n\n"
                
                "WHAT TO SWAP (from reference images to target):\n"
                "1. FACE: Complete facial features including:\n"
                "   - Eyes (shape, color, size, expression)\n"
                "   - Nose (structure, size, shape)\n"
                "   - Mouth (shape, lips, smile)\n"
                "   - Facial structure (cheekbones, jawline, chin)\n"
                "   - Skin tone and texture\n"
                "   - Unique features (freckles, moles, dimples, wrinkles)\n"
                "2. HAIR: Complete hairstyle including:\n"
                "   - Hair style, length, and volume\n"
                "   - Hair color and texture\n"
                "   - Hairline shape\n"
                "   - Hair parting and flow\n"
                "3. HEAD SHAPE: Overall head proportions and size\n\n"
                
                "MULTIPLE REFERENCE ANALYSIS:\n"
                "- Study ALL reference images carefully to understand the person's true appearance\n"
                "- Extract consistent facial features across all angles\n"
                "- Understand the hairstyle from multiple viewpoints\n"
                "- Synthesize the most accurate representation of the person\n\n"
                
                "ADAPTATION TO TARGET SCENE:\n"
                "- Adapt the head angle and pose to match the target image's pose\n"
                "- Adjust facial expression to fit the scene context (if needed)\n"
                "- Match the lighting from the target scene:\n"
                "  * Apply scene's light direction and intensity\n"
                "  * Add appropriate shadows and highlights\n"
                "  * Adjust skin tone for scene's color temperature\n"
                "  * Match overall brightness and exposure\n"
                "- Blend seamlessly with the neck and body\n\n"
                
                "WHAT TO PRESERVE (from target image):\n"
                "- Background environment and scenery (100% unchanged)\n"
                "- Body from neck down (pose, position, clothing)\n"
                "- Overall composition and framing\n"
                "- Scene atmosphere and mood\n"
                "- Depth of field and photographic style\n\n"
                
                "CRITICAL REQUIREMENTS:\n"
                "- The person in the final image MUST look like the reference person\n"
                "- Face recognition should match the reference photos\n"
                "- Hair must match the reference person's actual hairstyle\n"
                "- Result must look like a genuine photograph (no AI artifacts)\n"
                "- Seamless blending with no visible edges or transitions\n"
                "- Natural and photorealistic appearance"
            )
        else:
            prompt = (
                "FACE AND HAIR SWAP TASK:\n\n"
                "IMAGE ORDER:\n"
                "1. FIRST IMAGE: A scene photo with a placeholder person (TARGET scene/background to use)\n"
                "2. SECOND IMAGE: A reference photo of the real person (SOURCE for face and hair)\n\n"
                
                "PRIMARY OBJECTIVE:\n"
                "Replace the placeholder person's HEAD (face + hair) with the real person's HEAD from the reference image. "
                "The final result must look like the REAL PERSON standing in that scene.\n\n"
                
                "WHAT TO SWAP (from reference image to target):\n"
                "1. FACE: Complete facial features including:\n"
                "   - Eyes (shape, color, size, expression)\n"
                "   - Nose (structure, size, shape)\n"
                "   - Mouth (shape, lips, smile)\n"
                "   - Ears and facial structure\n"
                "   - Facial proportions (cheekbones, jawline, chin)\n"
                "   - Skin tone, texture, and complexion\n"
                "   - Unique identifying features (freckles, moles, dimples, wrinkles, facial hair)\n"
                "2. HAIR: Complete hairstyle including:\n"
                "   - Hair style, length, and volume\n"
                "   - Hair color and texture\n"
                "   - Hairline shape and position\n"
                "   - Hair parting and natural flow\n"
                "   - Bangs, layers, or any distinctive hair features\n"
                "3. HEAD: Overall head shape, size, and proportions\n\n"
                
                "EXTRACTION FROM REFERENCE:\n"
                "- Study the reference image carefully to understand the person's appearance\n"
                "- Extract ALL facial features accurately\n"
                "- Note the exact hairstyle, color, and texture\n"
                "- Identify unique characteristics that make this person recognizable\n"
                "- Understand facial proportions and head shape\n\n"
                
                "ADAPTATION TO TARGET SCENE:\n"
                "- Adapt the head angle and pose to match the target image's pose\n"
                "- Keep facial expression appropriate for the scene (or adapt slightly if needed)\n"
                "- Match the lighting from the target scene:\n"
                "  * Apply scene's light direction (front, side, back, etc.)\n"
                "  * Match light intensity and color temperature\n"
                "  * Add appropriate shadows on face and hair\n"
                "  * Add highlights where light hits the face and hair\n"
                "  * Adjust overall skin tone for scene lighting while keeping person's natural complexion\n"
                "- Blend seamlessly:\n"
                "  * Smooth transition at neck junction\n"
                "  * Natural blending around ears\n"
                "  * Proper integration of hairline with forehead\n"
                "  * No visible seams or edges\n\n"
                
                "WHAT TO PRESERVE (from target image):\n"
                "- Background environment and scenery (100% unchanged)\n"
                "- Body from neck down including:\n"
                "  * Body pose and position\n"
                "  * Clothing and accessories (except if they cover the face/hair)\n"
                "  * Hands and arms\n"
                "- Overall scene composition and framing\n"
                "- Scene atmosphere, mood, and depth of field\n"
                "- Photographic style and quality\n\n"
                
                "CRITICAL SUCCESS CRITERIA:\n"
                "1. The person in the final image MUST look exactly like the reference person\n"
                "2. Facial features must match the reference precisely\n"
                "3. Hairstyle must match the reference person's actual hair\n"
                "4. Someone who knows this person should recognize them immediately\n"
                "5. The result must look like a genuine, unedited photograph\n"
                "6. No AI artifacts, seams, or unnatural blending\n"
                "7. Lighting and shadows must look completely natural\n"
                "8. The person should look like they were actually photographed in that location"
            )
        
        return prompt
    
    def get_combined_prompt_description(
        self,
        place_name: str,
        place_description: Optional[str] = None,
        is_multiple: bool = False,
        keywords: Optional[Dict] = None
    ) -> str:
        """
        Get a combined description of the two-step process for database storage
        
        Args:
            place_name: Name of the location
            place_description: Optional description of the place
            is_multiple: Whether multiple user photos were used
            keywords: Optional keywords used
            
        Returns:
            Combined prompt description string
        """
        step1_prompt = self._build_placeholder_prompt(place_name, place_description, keywords)
        step2_prompt = self._build_faceswap_prompt(is_multiple)
        
        return f"TWO-STEP GENERATION PROCESS:\n\n=== STEP 1: PLACEHOLDER GENERATION ===\n{step1_prompt}\n\n=== STEP 2: FACE SWAP ===\n{step2_prompt}"
    
    async def _generate_placeholder_person_at_location(
        self,
        place_photo_path: str,
        place_name: str,
        place_description: Optional[str] = None,
        keywords: Optional[Dict] = None
    ) -> Optional[Image.Image]:
        """
        Step 1: Generate a photo with placeholder person at the location
        
        Args:
            place_photo_path: Path to the real place photo
            place_name: Name of the location
            place_description: Optional description of the place
            keywords: Optional keywords for weather, mood, outfit
            
        Returns:
            PIL Image with placeholder person at location, or None if generation fails
        """
        try:
            logger.info(f"Step 1: Generating placeholder person at {place_name}")
            
            # Load place photo
            place_image = Image.open(place_photo_path)
            place_image = fix_image_orientation(place_image)
            logger.info(f"Loaded place photo: {place_image.size}")
            
            # Build prompt
            prompt = self._build_placeholder_prompt(place_name, place_description, keywords)
            logger.debug(f"Step 1 prompt length: {len(prompt)}")
            
            # Call Gemini API
            logger.info("Calling Gemini API for step 1 (placeholder generation)...")
            contents = [prompt, place_image]
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents
            )
            logger.debug("Received response from Gemini API (step 1)")
            
            # Extract generated image
            image = self._extract_image_from_response(response)
            if image:
                logger.info(f"Step 1 successful: Generated placeholder image {image.size}")
            else:
                logger.warning("Step 1 failed: No image in response")
            
            return image
            
        except Exception as e:
            logger.error(f"Error in step 1 (placeholder generation): {str(e)}", exc_info=True)
            return None
    
    async def _swap_face(
        self,
        placeholder_image: Image.Image,
        user_photo_paths: List[str]
    ) -> Optional[Image.Image]:
        """
        Step 2: Swap the placeholder face with user's actual face
        
        Args:
            placeholder_image: The image from step 1 with placeholder person
            user_photo_paths: List of paths to user's photos
            
        Returns:
            PIL Image with face swapped, or None if generation fails
        """
        try:
            logger.info(f"Step 2: Swapping face with {len(user_photo_paths)} user photo(s)")
            
            # Load user photos
            user_images = []
            for path in user_photo_paths:
                image = Image.open(path)
                image = fix_image_orientation(image)
                user_images.append(image)
                logger.debug(f"Loaded user image: {image.size}")
            
            # Build prompt
            is_multiple = len(user_images) > 1
            prompt = self._build_faceswap_prompt(is_multiple)
            logger.debug(f"Step 2 prompt length: {len(prompt)}")
            
            # Call Gemini API
            logger.info("Calling Gemini API for step 2 (face swap)...")
            logger.info(f"Image order: 1) Placeholder ({placeholder_image.size}), 2-{len(user_images)+1}) User photos")
            logger.debug(f"User photo sizes: {[img.size for img in user_images]}")
            
            contents = [prompt, placeholder_image] + user_images
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents
            )
            logger.debug("Received response from Gemini API (step 2)")
            
            # Extract generated image
            image = self._extract_image_from_response(response)
            if image:
                logger.info(f"Step 2 successful: Face swapped image {image.size}")
            else:
                logger.warning("Step 2 failed: No image in response")
            
            return image
            
        except Exception as e:
            logger.error(f"Error in step 2 (face swap): {str(e)}", exc_info=True)
            return None
    
    def _extract_image_from_response(self, response) -> Optional[Image.Image]:
        """
        Extract image from Gemini API response
        
        Args:
            response: Gemini API response object
            
        Returns:
            PIL Image if found, None otherwise
        """
        try:
            # Try to find image in response.parts
            if response.parts and len(response.parts) > 0:
                for part in response.parts:
                    if hasattr(part, 'inline_data') and part.inline_data:
                        mime_type = getattr(part.inline_data, 'mime_type', '')
                        if mime_type and mime_type.startswith('image/'):
                            image_bytes = part.inline_data.data
                            image = Image.open(io.BytesIO(image_bytes))
                            return image
            
            # Fallback: check candidates structure
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    for part in candidate.content.parts:
                        if hasattr(part, 'inline_data') and part.inline_data:
                            mime_type = getattr(part.inline_data, 'mime_type', '')
                            if mime_type and mime_type.startswith('image/'):
                                image_bytes = part.inline_data.data
                                image = Image.open(io.BytesIO(image_bytes))
                                return image
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting image from response: {str(e)}", exc_info=True)
            return None
    
    async def save_generated_image(self, image: Image.Image, output_path: str) -> bool:
        """Save generated image to file with optimized quality"""
        try:
            logger.debug(f"Saving generated image to: {output_path}")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Save with high quality and optimize for web
            image.save(
                output_path, 
                format='JPEG', 
                quality=95,
                optimize=True,
                progressive=True  # Progressive JPEG for better web loading
            )
            logger.info(f"Successfully saved generated image: {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving image: {str(e)}", exc_info=True)
            return False

