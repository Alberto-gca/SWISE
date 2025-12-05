/*
 * Multi-Head Sonar Example
 * Connect to an ethernet connected sonar, acquire and save pings on all heads
 * Note: Copy dll files from lib folder to output folder before running project.
 */

#include <stdio.h>
#include <stdlib.h>

#include <bvt_sdk.h>

#define SAVE_IMG_PGM
//#define SAVE_IMG_PPM
#define MAX_SONAR_HEADS  (6)


int main( int argc, char *argv[] )
{
	int ret;
	
	// Create a new BVTSonar Object
	BVTSonar son = BVTSonar_Create();
	if( son == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}

	// Open the live sonar
	ret = BVTSonar_Open(son, "NET", "192.168.1.45");
	if( ret != 0 )
	{
		printf("BVTSonar_Open: ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}

	BVTHead son_head;

    int headcount;
    BVTSonar_GetHeadCount(son, &headcount);
    printf("The sonar has %d heads.\n", headcount);


	int head_number = 0;
	// Get each head, and set the range
	if (argc == 2){
	   head_number = atoi(argv[1]);
	   if (head_number >= headcount)
	   {
	      printf("Head number input is greater than aviable number of heads");
	      return 1;
	   }
	}
		// Get the head
	ret = BVTSonar_GetHead(son, head_number, &son_head);
	if( ret != 0 )
	{
	   // Some sonars will return more heads than they actually have,
	   // though shouldn't be the case with multiple head sonars.
	   printf("BVTSonar_GetHead for head %d: ret=%s\n", head_number, BVTError_GetString(ret) );
	}else
	{
	   // Set the range window to be 1m to 40m
	   BVTHead_SetRange(son_head, 1, 40);
	}

	////////////////////////////////////////////////
	// Create a file "sonar" to save some pings to
	BVTSonar file = BVTSonar_Create();
	if( file == NULL )
	{
		printf("BVTSonar_Create: failed\n");
		return 1;
	}

	// Create the file, which "clones" the live sonar parameters to the 
	// file "sonar." 
	ret = BVTSonar_CreateFile(file, "out.son", son, "");
	if( ret != 0 )
	{
		printf("BVTSonar_CreateFile: ret=ret=%s\n", BVTError_GetString(ret) );
		return 1;
	}

	// Get each of the file heads
	BVTHead file_head;

		ret = BVTSonar_GetHead(file, head_number, &file_head);
		if( ret != 0 )
		{
			printf("BVTSonar_GetHead: ret=%s\n", BVTError_GetString(ret) );
			return 1;
		}


	////////////////////////////////////////////////
	// Now, let's go get some pings!
	//
			BVTPing ping = NULL;

			printf("Getting ping on head %d\n", head_number);

			ret = BVTHead_GetPing (son_head, -1, &ping );
			if( ret != 0 )
			{
				printf("BVTHead_GetPing: ret=%s\n", BVTError_GetString(ret) );
				return 1;
			}

			//esto escribe en out.son
			ret = BVTHead_PutPing( file_head, ping );
			if( ret != 0 )
			{
				printf("BVTHead_PutPing: ret=%s\n", BVTError_GetString(ret) );
				return 1;
			}

			// Generate an image from the ping
			BVTImageGenerator ig = BVTImageGenerator_Create();
			//sustituir head por la head que sea 
			BVTImageGenerator_SetHead(ig, son_head);
			BVTMagImage img;

			ret = BVTImageGenerator_GetImageXY(ig, ping, &img);
			if( ret != 0 )
			{
			       printf("BVTImageGenerator_GetImageXY: ret=%d\n", ret);
			       return 1;
			}

#ifdef SAVE_IMG_PGM		
	// Save it to a PGM (PortableGreyMap)
	ret = BVTMagImage_SavePGM(img, "img.pgm");
	if( ret != 0 )
	{
		printf("BVTMagImage_SavePGM: ret=%d\n", ret);
		return 1;
	}
#endif

#ifdef SAVE_IMG_PPM
	// Build a color mapper
	BVTColorMapper mapper;
	mapper = BVTColorMapper_Create();
	if( mapper == NULL )
	{
		printf("BVTColorMapper_Create: failed\n");
		return 1;
	}
	
	// Load the bone colormap
	ret = BVTColorMapper_Load(mapper, "../colormaps/bone.cmap");
	if( ret != 0 )
	{
		printf("BVTColorMapper_Load: ret=%d\n", ret);
		return 1;
	}

	
	// Perform the colormapping
	BVTColorImage cimg;
	ret = BVTColorMapper_MapImage(mapper, img, &cimg);
	if( ret != 0 )
	{
		printf("BVTColorMapper_MapImage: ret=%d\n", ret);
		return 1;
	}
	printf("\n");
	
	// Save it to a PPM (PortablePixMap)
	ret = BVTColorImage_SavePPM(cimg, "cimg.ppm");
	if( ret != 0 )
	{
		printf("BVTColorImage_SavePPM: ret=%d\n", ret);
		return 1;
	}

	BVTColorImage_Destroy(cimg);
	BVTColorMapper_Destroy(mapper);
#endif

	// Clean up
	BVTMagImage_Destroy(img);

			BVTPing_Destroy(ping);

	BVTSonar_Destroy( file );  // This also closes the file properly.
	BVTSonar_Destroy( son );

	return 0;
}
